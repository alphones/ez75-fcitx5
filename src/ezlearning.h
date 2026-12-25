#ifndef EZLEARNING_H
#define EZLEARNING_H

#include <cstddef>
#include <cstdint>
#include <functional>
#include <optional>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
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

struct CommittedAtom {
    std::string code;
    std::string word;
};

struct AutoPhraseEntry {
    std::string code;
    std::string phrase;
};

bool isPureCJK(std::string_view utf8Text);
size_t utf8CharCount(std::string_view utf8Text);
std::string buildEzPhraseCode(const std::vector<CommittedAtom> &atoms,
                              size_t startIdx, size_t len);

class EzLearningStore {
public:
    bool load(const std::string &path);
    bool save(const std::string &path);

    void recordSelection(const std::string &code, const std::string &word);
    void recordContext(const std::string &prevWord, const std::string &curWord);
    std::vector<AutoPhraseEntry> observeConsecutiveAtoms(
        const std::vector<CommittedAtom> &recentAtoms, int threshold,
        const std::function<bool(const std::string &code,
                                 const std::string &phrase)> &alreadyExistsFn);

    bool shouldFlush(size_t batchThreshold = 20) const;
    bool isDirty() const { return dirty_; }
    size_t size() const { return stats_.size(); }
    size_t bigramSize() const { return bigrams_.size(); }
    const std::vector<AutoPhraseEntry> &autoPhrases() const {
        return autoPhrases_;
    }

    std::optional<LearningStats> lookup(const std::string &code,
                                        const std::string &word) const;
    std::optional<LearningStats> lookupContext(const std::string &prevWord,
                                               const std::string &curWord) const;

    void sortCandidates(const std::string &code,
                        std::vector<CandidateRankItem> &items,
                        LearningOrder order,
                        const std::string &prevWord = "",
                        bool useContext = false) const;

private:
    static std::string makeKey(const std::string &first,
                               const std::string &second);

    std::unordered_map<std::string, LearningStats> stats_;
    std::unordered_map<std::string, LearningStats> bigrams_;
    std::unordered_map<std::string, int> autoPhraseObs_;
    std::vector<AutoPhraseEntry> autoPhrases_;
    std::unordered_set<std::string> autoPhraseSet_;
    uint64_t seqCounter_ = 0;
    size_t pendingWrites_ = 0;
    bool dirty_ = false;
};

} // namespace fcitx

#endif
