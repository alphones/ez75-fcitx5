#ifndef EZENGINE_H
#define EZENGINE_H

#include "ezconfig.h"
#include "ezdict.h"
#include "ezengine_core.h"
#include "ezlearning.h"
#include "ezlm.h"
#include <fcitx/addonfactory.h>
#include <fcitx/addoninstance.h>
#include <fcitx/inputmethodengine.h>
#include <fcitx/instance.h>
#include <cstdint>
#include <string>

namespace fcitx {

class EzState;

class EzEngine : public InputMethodEngine {
public:
    explicit EzEngine(Instance *instance);
    ~EzEngine() override;

    void keyEvent(const InputMethodEntry &entry, KeyEvent &keyEvent) override;
    void activate(const InputMethodEntry &entry, InputContextEvent &event) override;
    void deactivate(const InputMethodEntry &entry, InputContextEvent &event) override;
    void reset(const InputMethodEntry &entry, InputContextEvent &event) override;

    const Configuration *getConfig() const override { return &config_; }
    void setConfig(const RawConfig &config) override;
    void reloadConfig() override;
    void save() override;

    Instance *instance() { return instance_; }
    ez75::EzDictionary *mainDict() { return &mainEzDict_; }
    const ez75::EzDictionary *zhuyinDict() const { return &zhuyinEzDict_; }
    const ez75::EzLanguageModel *languageModel() const { return &lm_; }
    ez75::EzLearningStore *learningStore() { return &learningStore_; }
    FactoryFor<EzState> &factory() { return factory_; }
    const EzConfig &config() const { return config_; }
    uint64_t configVersion() const { return configVersion_; }

    ez75::EzConfigData buildCoreConfig() const;
    void ensureZhuyinLoaded() const;
    bool flushLearningStore();

private:
    std::string locateDataFile(const std::string &filename) const;

    Instance *instance_;
    ez75::EzDictionary mainEzDict_;
    mutable ez75::EzDictionary zhuyinEzDict_;
    std::string zhuyinDictPath_;
    mutable bool zhuyinLoadAttempted_ = false;
    ez75::EzLanguageModel lm_;
    ez75::EzLearningStore learningStore_;
    std::string learningPath_;
    FactoryFor<EzState> factory_;
    EzConfig config_;
    uint64_t configVersion_ = 1;
};

class EzEngineFactory : public AddonFactory {
public:
    AddonInstance *create(AddonManager *manager) override;
};

} // namespace fcitx

#endif
