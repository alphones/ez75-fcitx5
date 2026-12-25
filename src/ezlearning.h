#ifndef EZLEARNING_H
#define EZLEARNING_H

#include <cstddef>
#include <cstdint>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

namespace fcitx {

enum class LearningOrder { Off, MRU, Frequency };

struct LearningStats {
    uint32_t count = 0;
    uint64_t lastUsedSeq = 0;
};

struct CandidateRankItem {
    std::string code;
    std::string word;
    uint32_t dictIndex = 0;
    int flagPriority = 2; // 0 = User, 1 = Auto (legacy user.dict), 2 = main dict
};

class EzLearningStore {
public:
    bool load(const std::string &path);
    bool save(const std::string &path);

    void recordSelection(const std::string &code, const std::string &word);
    bool shouldFlush(size_t batchThreshold = 20) const;
    bool isDirty() const { return dirty_; }
    size_t size() const { return stats_.size(); }

    std::optional<LearningStats> lookup(const std::string &code,
                                        const std::string &word) const;

    void sortCandidates(const std::string &code,
                        std::vector<CandidateRankItem> &items,
                        LearningOrder order) const;

private:
    static std::string makeKey(const std::string &code,
                               const std::string &word);

    std::unordered_map<std::string, LearningStats> stats_;
    uint64_t seqCounter_ = 0;
    size_t pendingWrites_ = 0;
    bool dirty_ = false;
};

} // namespace fcitx

#endif
