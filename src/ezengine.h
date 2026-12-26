#ifndef EZENGINE_H
#define EZENGINE_H

#include "ezconfig.h"
#include "ezlearning.h"
#include <fcitx/addonfactory.h>
#include <fcitx/addoninstance.h>
#include <fcitx/instance.h>
#include <fcitx/inputmethodengine.h>
#include <fcitx-utils/key.h>
#include <libime/table/tablebaseddictionary.h>
#include <memory>
#include <string>
#include <unordered_map>

namespace fcitx {

class EzState;

class EzEngine : public InputMethodEngine {
public:
    EzEngine(Instance *instance);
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
    const libime::TableBasedDictionary *dictionary() const { return &dict_; }
    const libime::TableBasedDictionary *zhuyinDictionary() const;
    FactoryFor<EzState> &factory() { return factory_; }
    const EzConfig &config() const { return config_; }
    const EzLearningStore &learningStore() const { return learningStore_; }
    LearningOrder learningOrder() const;
    std::string lookupCharCode(const std::string &singleChar) const;
    void learnWord(const std::string &code, const std::string &word);
    void recordCommittedWord(const std::string &code, const std::string &word,
                             const std::string &prevWord,
                             const std::vector<CommittedAtom> &recentAtoms);

private:
    bool loadDictionary(const std::string &path);

    Instance *instance_;
    libime::TableBasedDictionary dict_;
    mutable libime::TableBasedDictionary zhuyinDict_;
    std::string zhuyinDictPath_;
    mutable bool zhuyinLoadAttempted_ = false;
    mutable bool zhuyinLoaded_ = false;
    FactoryFor<EzState> factory_;
    EzConfig config_;
    EzLearningStore learningStore_;
    std::string userDictPath_;
    std::string learningPath_;
    mutable std::unordered_map<std::string, std::string> reverseCache_;
};

class EzEngineFactory : public AddonFactory {
public:
    AddonInstance *create(AddonManager *manager) override;
};

} // namespace fcitx

#endif
