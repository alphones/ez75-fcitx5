#include "ezengine.h"
#include "ezstate.h"
#include <fcitx-config/iniparser.h>
#include <fcitx-utils/fs.h>
#include <fcitx-utils/log.h>
#include <fcitx-utils/standardpath.h>
#include <fcitx-utils/stringutils.h>
#include <fcitx/addonmanager.h>
#include <fcitx/event.h>
#include <fcitx/inputcontext.h>

namespace fcitx {

namespace {

constexpr char kConfigPath[] = "conf/ez75table.conf";

} // namespace

std::string EzEngine::locateDataFile(const std::string &filename) const {
    auto rel = stringutils::joinPath("table", filename);
    auto located = StandardPath::global().locate(StandardPath::Type::PkgData, rel);
    if (!located.empty()) {
        return located;
    }
    return stringutils::joinPath(FCITX_INSTALL_PKGDATADIR, rel);
}

EzEngine::EzEngine(Instance *instance)
    : instance_(instance)
    , factory_([this](InputContext &ic) { return new EzState(this, &ic); }) {
    instance_->inputContextManager().registerProperty("ez75State", &factory_);
    reloadConfig();

    const std::string mainDictPath = locateDataFile("ez75-main.ezdict");
    if (!mainEzDict_.open(mainDictPath)) {
        FCITX_ERROR() << "Failed to load main dictionary: " << mainDictPath;
    }

    zhuyinDictPath_ = locateDataFile("ez75-zhuyin.ezdict");

    const std::string lmPath = locateDataFile("ez75-lm.ezlm");
    if (!lm_.open(lmPath)) {
        FCITX_WARN() << "Failed to load language model (sentence mode degraded): "
                     << lmPath;
    }

    auto userTableDir = stringutils::joinPath(
        StandardPath::global().userDirectory(StandardPath::Type::PkgData),
        "table");
    learningPath_ = stringutils::joinPath(userTableDir, "ez75-learning.tsv");
    if (!learningStore_.load(learningPath_)) {
        FCITX_WARN() << "Failed to load learning store: " << learningPath_;
    } else {
        for (const auto &ap : learningStore_.autoPhrases()) {
            mainEzDict_.insertAutoPhrase(ap.code, ap.phrase);
        }
    }
}

EzEngine::~EzEngine() {
    save();
}

void EzEngine::reloadConfig() {
    readAsIni(config_, kConfigPath);
    ++configVersion_;
}

void EzEngine::setConfig(const RawConfig &config) {
    config_.load(config, true);
    safeSaveAsIni(config_, kConfigPath);
    ++configVersion_;
}

void EzEngine::save() {
    (void)flushLearningStore();
}

bool EzEngine::flushLearningStore() {
    if (learningPath_.empty() || !learningStore_.isDirty()) {
        return true;
    }
    if (!learningStore_.save(learningPath_)) {
        FCITX_WARN() << "Failed to save learning store: " << learningPath_;
        return false;
    }
    return true;
}

void EzEngine::ensureZhuyinLoaded() const {
    if (!zhuyinLoadAttempted_) {
        zhuyinLoadAttempted_ = true;
        if (!zhuyinDictPath_.empty() && fs::isreg(zhuyinDictPath_)) {
            if (!zhuyinEzDict_.open(zhuyinDictPath_)) {
                FCITX_WARN() << "Failed to load zhuyin dictionary: "
                             << zhuyinDictPath_;
            }
        }
    }
}

ez75::EzConfigData EzEngine::buildCoreConfig() const {
    ez75::EzConfigData cfg;
    cfg.pageSize = *config_.pageSize;
    cfg.commitOnNextCode = *config_.commitOnNextCode;
    switch (*config_.learningMode) {
    case EzLearningMode::Off:
        cfg.learningMode = ez75::LearningOrder::Off;
        break;
    case EzLearningMode::Frequency:
        cfg.learningMode = ez75::LearningOrder::Frequency;
        break;
    case EzLearningMode::MRU:
    default:
        cfg.learningMode = ez75::LearningOrder::MRU;
        break;
    }
    cfg.livePreview = *config_.livePreview;
    cfg.showNoMatchHint = *config_.showNoMatchHint;
    cfg.contextRanking = *config_.contextRanking;
    cfg.autoPhrase = *config_.autoPhrase;
    cfg.autoPhraseThreshold = *config_.autoPhraseThreshold;
    cfg.tempEnglishMode = *config_.tempEnglishMode;
    switch (*config_.radicalHintMode) {
    case EzRadicalHintMode::ReverseLookup:
        cfg.radicalHintMode = ez75::RadicalHintMode::ReverseLookup;
        break;
    case EzRadicalHintMode::Always:
        cfg.radicalHintMode = ez75::RadicalHintMode::Always;
        break;
    case EzRadicalHintMode::Off:
    default:
        cfg.radicalHintMode = ez75::RadicalHintMode::Off;
        break;
    }
    switch (*config_.sentenceMode) {
    case EzSentenceMode::Off:
        cfg.sentenceMode = ez75::SentenceMode::Off;
        break;
    case EzSentenceMode::ContinuousStream:
    default:
        cfg.sentenceMode = ez75::SentenceMode::ContinuousStream;
        break;
    }
    return cfg;
}

void EzEngine::keyEvent(const InputMethodEntry &, KeyEvent &keyEvent) {
    if (keyEvent.isRelease() || keyEvent.key().isModifier()) {
        return;
    }

    auto *ic = keyEvent.inputContext();
    auto *state = ic->propertyFor(&factory_);
    state->keyEvent(keyEvent);
}

void EzEngine::activate(const InputMethodEntry &, InputContextEvent &) {}

void EzEngine::deactivate(const InputMethodEntry &, InputContextEvent &event) {
    auto *state = event.inputContext()->propertyFor(&factory_);
    state->reset();
}

void EzEngine::reset(const InputMethodEntry &, InputContextEvent &event) {
    auto *state = event.inputContext()->propertyFor(&factory_);
    state->reset();
}

AddonInstance *EzEngineFactory::create(AddonManager *manager) {
    return new EzEngine(manager->instance());
}

} // namespace fcitx

FCITX_ADDON_FACTORY(fcitx::EzEngineFactory)
