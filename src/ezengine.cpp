#include "ezengine.h"
#include "ezstate.h"
#include <fcitx-config/iniparser.h>
#include <fcitx-utils/fs.h>
#include <fcitx-utils/log.h>
#include <fcitx-utils/standardpath.h>
#include <fcitx-utils/stringutils.h>
#include <fcitx-utils/utf8.h>
#include <fcitx/addonmanager.h>
#include <fcitx/event.h>
#include <fcitx/inputcontext.h>
#include <fcitx/inputpanel.h>

namespace fcitx {

namespace {

constexpr char kConfigPath[] = "conf/ez75table.conf";
constexpr size_t kLearningFlushThreshold = 20;

} // namespace

EzEngine::EzEngine(Instance *instance)
    : instance_(instance)
    , factory_([this](InputContext &ic) { return new EzState(this, &ic); }) {
    instance_->inputContextManager().registerProperty("ez75State", &factory_);
    reloadConfig();

    auto dictPath = stringutils::joinPath(
        FCITX_INSTALL_PKGDATADIR, "table", "ez75-ov-ori.main.dict");
    if (!loadDictionary(dictPath)) {
        FCITX_ERROR() << "Failed to load dictionary: " << dictPath;
    }

    zhuyinDictPath_ = stringutils::joinPath(
        FCITX_INSTALL_PKGDATADIR, "table", "ez75-zhuyin.dict");

    auto userTableDir = stringutils::joinPath(
        StandardPath::global().userDirectory(StandardPath::Type::PkgData),
        "table");
    userDictPath_ = stringutils::joinPath(userTableDir, "ez75-ov-ori.user.dict");
    if (fs::isreg(userDictPath_)) {
        try {
            dict_.loadUser(userDictPath_.c_str());
        } catch (const std::exception &e) {
            FCITX_WARN() << "Failed to load user dictionary " << userDictPath_
                         << ": " << e.what();
        }
    }

    learningPath_ = stringutils::joinPath(userTableDir, "ez75-learning.tsv");
    if (!learningStore_.load(learningPath_)) {
        FCITX_WARN() << "Failed to load learning store: " << learningPath_;
    } else {
        for (const auto &ap : learningStore_.autoPhrases()) {
            if (dict_.wordExists(ap.code, ap.phrase) ==
                libime::PhraseFlag::Invalid) {
                dict_.insert(ap.code, ap.phrase, libime::PhraseFlag::Auto);
            }
        }
    }
}

EzEngine::~EzEngine() {
    save();
}

void EzEngine::reloadConfig() {
    readAsIni(config_, kConfigPath);
}

void EzEngine::setConfig(const RawConfig &config) {
    config_.load(config, true);
    safeSaveAsIni(config_, kConfigPath);
}

void EzEngine::save() {
    if (!learningPath_.empty() && learningStore_.isDirty()) {
        if (!learningStore_.save(learningPath_)) {
            FCITX_WARN() << "Failed to save learning store: " << learningPath_;
        }
    }
}

LearningOrder EzEngine::learningOrder() const {
    switch (*config_.learningMode) {
    case EzLearningMode::Off:
        return LearningOrder::Off;
    case EzLearningMode::Frequency:
        return LearningOrder::Frequency;
    case EzLearningMode::MRU:
    default:
        return LearningOrder::MRU;
    }
}

const libime::TableBasedDictionary *EzEngine::zhuyinDictionary() const {
    if (!zhuyinLoadAttempted_) {
        zhuyinLoadAttempted_ = true;
        if (fs::isreg(zhuyinDictPath_)) {
            try {
                zhuyinDict_.load(zhuyinDictPath_.c_str(),
                                 libime::TableFormat::Binary);
                zhuyinLoaded_ = true;
            } catch (const std::exception &e) {
                FCITX_WARN() << "Failed to load zhuyin dictionary "
                             << zhuyinDictPath_ << ": " << e.what();
            }
        }
    }
    return zhuyinLoaded_ ? &zhuyinDict_ : nullptr;
}

std::string EzEngine::lookupCharCode(const std::string &singleChar) const {
    if (singleChar.empty()) {
        return {};
    }
    auto it = reverseCache_.find(singleChar);
    if (it != reverseCache_.end()) {
        return it->second;
    }
    std::string code =
        dict_.reverseLookup(singleChar, libime::PhraseFlag::None);
    if (code.empty() || code[0] == '\\' || code.size() > 4) {
        code.clear();
    }
    reverseCache_.emplace(singleChar, code);
    return code;
}

bool EzEngine::loadDictionary(const std::string &path) {
    try {
        dict_.load(path.c_str(), libime::TableFormat::Binary);
    } catch (const std::exception &e) {
        FCITX_ERROR() << "Error loading dictionary " << path << ": "
                      << e.what();
        return false;
    }

    return true;
}

void EzEngine::learnWord(const std::string &code, const std::string &word) {
    recordCommittedWord(code, word, "", {});
}

void EzEngine::recordCommittedWord(
    const std::string &code, const std::string &word,
    const std::string &prevWord,
    const std::vector<CommittedAtom> &recentAtoms) {
    if (*config_.learningMode != EzLearningMode::Off) {
        learningStore_.recordSelection(code, word);
        if (*config_.contextRanking && !prevWord.empty() &&
            isPureCJK(prevWord) && isPureCJK(word)) {
            learningStore_.recordContext(prevWord, word);
        }
    }
    if (*config_.autoPhrase && recentAtoms.size() >= 2) {
        auto learned = learningStore_.observeConsecutiveAtoms(
            recentAtoms, *config_.autoPhraseThreshold,
            [this](const std::string &c, const std::string &p) {
                return dict_.wordExists(c, p) != libime::PhraseFlag::Invalid;
            });
        for (const auto &ap : learned) {
            dict_.insert(ap.code, ap.phrase, libime::PhraseFlag::Auto);
        }
    }
    if (learningStore_.shouldFlush(kLearningFlushThreshold)) {
        save();
    }
}

void EzEngine::keyEvent(const InputMethodEntry &entry, KeyEvent &keyEvent) {
    if (keyEvent.isRelease() || keyEvent.key().isModifier()) {
        return;
    }

    auto *ic = keyEvent.inputContext();
    auto *state = ic->propertyFor(&factory_);
    state->keyEvent(keyEvent);
}

void EzEngine::activate(const InputMethodEntry &entry, InputContextEvent &event) {
}

void EzEngine::deactivate(const InputMethodEntry &entry, InputContextEvent &event) {
    auto *state = event.inputContext()->propertyFor(&factory_);
    state->reset();
}

void EzEngine::reset(const InputMethodEntry &entry, InputContextEvent &event) {
    auto *state = event.inputContext()->propertyFor(&factory_);
    state->reset();
}

AddonInstance *EzEngineFactory::create(AddonManager *manager) {
    return new EzEngine(manager->instance());
}

} // namespace fcitx

FCITX_ADDON_FACTORY(fcitx::EzEngineFactory)
