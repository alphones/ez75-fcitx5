#include "ezengine.h"
#include "ezstate.h"
#include <fcitx-utils/fs.h>
#include <fcitx-utils/log.h>
#include <fcitx-utils/stringutils.h>
#include <fcitx-utils/utf8.h>
#include <fcitx-utils/standardpath.h>
#include <fcitx/addonmanager.h>
#include <fcitx/event.h>
#include <fcitx/inputcontext.h>
#include <fcitx/inputpanel.h>

namespace fcitx {

EzEngine::EzEngine(Instance *instance)
    : instance_(instance)
    , factory_([this](InputContext &ic) { return new EzState(this, &ic); }) {
    instance_->inputContextManager().registerProperty("ez75State", &factory_);

    auto dictPath = stringutils::joinPath(
        FCITX_INSTALL_PKGDATADIR, "table", "ez75-ov-ori.main.dict");
    if (!loadDictionary(dictPath)) {
        FCITX_ERROR() << "Failed to load dictionary: " << dictPath;
    }

    userDictPath_ = stringutils::joinPath(
        StandardPath::global().userDirectory(StandardPath::Type::PkgData),
        "table", "ez75-ov-ori.user.dict");
    if (fs::isreg(userDictPath_)) {
        try {
            dict_.loadUser(userDictPath_.c_str());
        } catch (const std::exception &e) {
            FCITX_WARN() << "Failed to load user dictionary " << userDictPath_
                         << ": " << e.what();
        }
    }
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
    dict_.insert(code, word, libime::PhraseFlag::Auto);
    try {
        fs::makePath(fs::dirName(userDictPath_));
        dict_.saveUser(userDictPath_.c_str());
    } catch (const std::exception &e) {
        FCITX_WARN() << "Failed to save user dictionary " << userDictPath_
                     << ": " << e.what();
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
