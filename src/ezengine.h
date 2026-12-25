#ifndef EZENGINE_H
#define EZENGINE_H

#include <fcitx/addonfactory.h>
#include <fcitx/addoninstance.h>
#include <fcitx/instance.h>
#include <fcitx/inputmethodengine.h>
#include <fcitx-utils/key.h>
#include <libime/table/tablebaseddictionary.h>
#include <memory>
#include <string>
#include <unordered_set>

namespace fcitx {

class EzState;

class EzEngine : public InputMethodEngine {
public:
    EzEngine(Instance *instance);
    ~EzEngine() = default;

    void keyEvent(const InputMethodEntry &entry, KeyEvent &keyEvent) override;
    void activate(const InputMethodEntry &entry, InputContextEvent &event) override;
    void deactivate(const InputMethodEntry &entry, InputContextEvent &event) override;
    void reset(const InputMethodEntry &entry, InputContextEvent &event) override;

    Instance *instance() { return instance_; }
    const libime::TableBasedDictionary *dictionary() const { return &dict_; }
    FactoryFor<EzState> &factory() { return factory_; }
    void learnWord(const std::string &code, const std::string &word);

private:
    bool loadDictionary(const std::string &path);

    Instance *instance_;
    libime::TableBasedDictionary dict_;
    std::unordered_set<uint32_t> keycodeChars_;
    FactoryFor<EzState> factory_;
    std::string userDictPath_;
};

class EzEngineFactory : public AddonFactory {
public:
    AddonInstance *create(AddonManager *manager) override;
};

} // namespace fcitx

#endif
