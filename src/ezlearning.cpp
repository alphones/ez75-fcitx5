#include "ezlearning.h"

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <limits>

namespace fcitx {

namespace {

bool decodeNextUtf8(std::string_view text, size_t &pos, uint32_t &cp) {
    if (pos >= text.size()) {
        return false;
    }
    unsigned char b0 = static_cast<unsigned char>(text[pos]);
    if (b0 < 0x80) {
        cp = b0;
        pos += 1;
        return true;
    }
    if ((b0 & 0xE0) == 0xC0 && pos + 1 < text.size()) {
        unsigned char b1 = static_cast<unsigned char>(text[pos + 1]);
        if ((b1 & 0xC0) != 0x80) {
            return false;
        }
        cp = ((b0 & 0x1F) << 6) | (b1 & 0x3F);
        if (cp < 0x80) {
            return false;
        }
        pos += 2;
        return true;
    }
    if ((b0 & 0xF0) == 0xE0 && pos + 2 < text.size()) {
        unsigned char b1 = static_cast<unsigned char>(text[pos + 1]);
        unsigned char b2 = static_cast<unsigned char>(text[pos + 2]);
        if ((b1 & 0xC0) != 0x80 || (b2 & 0xC0) != 0x80) {
            return false;
        }
        cp = ((b0 & 0x0F) << 12) | ((b1 & 0x3F) << 6) | (b2 & 0x3F);
        if (cp < 0x800 || (cp >= 0xD800 && cp <= 0xDFFF)) {
            return false;
        }
        pos += 3;
        return true;
    }
    if ((b0 & 0xF8) == 0xF0 && pos + 3 < text.size()) {
        unsigned char b1 = static_cast<unsigned char>(text[pos + 1]);
        unsigned char b2 = static_cast<unsigned char>(text[pos + 2]);
        unsigned char b3 = static_cast<unsigned char>(text[pos + 3]);
        if ((b1 & 0xC0) != 0x80 || (b2 & 0xC0) != 0x80 ||
            (b3 & 0xC0) != 0x80) {
            return false;
        }
        cp = ((b0 & 0x07) << 18) | ((b1 & 0x3F) << 12) | ((b2 & 0x3F) << 6) |
             (b3 & 0x3F);
        if (cp < 0x10000 || cp > 0x10FFFF) {
            return false;
        }
        pos += 4;
        return true;
    }
    return false;
}

bool isCJKCodepoint(uint32_t cp) {
    return (cp >= 0x4E00 && cp <= 0x9FFF) || (cp >= 0x3400 && cp <= 0x4DBF);
}

bool isValidAtomCode(const std::string &code) {
    return !code.empty() && code.size() <= 2 && code[0] != '\\' &&
           code[0] != '/';
}

std::vector<std::string_view> splitTabs(std::string_view line) {
    std::vector<std::string_view> parts;
    size_t start = 0;
    while (true) {
        size_t pos = line.find('\t', start);
        if (pos == std::string_view::npos) {
            parts.push_back(line.substr(start));
            break;
        }
        parts.push_back(line.substr(start, pos - start));
        start = pos + 1;
    }
    return parts;
}

bool parseStatsEntry(std::string_view first, std::string_view second,
                     std::string_view countStr, std::string_view seqStr,
                     std::unordered_map<std::string, LearningStats> &target,
                     uint64_t &seqCounter) {
    if (first.empty() || second.empty()) {
        return false;
    }
    try {
        unsigned long countVal = std::stoul(std::string(countStr));
        unsigned long long seqVal = std::stoull(std::string(seqStr));
        if (countVal > std::numeric_limits<uint32_t>::max()) {
            countVal = std::numeric_limits<uint32_t>::max();
        }
        LearningStats s{static_cast<uint32_t>(countVal),
                        static_cast<uint64_t>(seqVal)};
        std::string key;
        key.reserve(first.size() + 1 + second.size());
        key.append(first);
        key.push_back('\t');
        key.append(second);
        target[std::move(key)] = s;
        if (s.lastUsedSeq > seqCounter) {
            seqCounter = s.lastUsedSeq;
        }
        return true;
    } catch (const std::exception &) {
        return false;
    }
}

} // namespace

size_t utf8CharCount(std::string_view utf8Text) {
    size_t pos = 0;
    size_t count = 0;
    uint32_t cp = 0;
    while (pos < utf8Text.size()) {
        if (!decodeNextUtf8(utf8Text, pos, cp)) {
            return 0;
        }
        ++count;
    }
    return count;
}

bool isPureCJK(std::string_view utf8Text) {
    if (utf8Text.empty()) {
        return false;
    }
    size_t pos = 0;
    uint32_t cp = 0;
    while (pos < utf8Text.size()) {
        if (!decodeNextUtf8(utf8Text, pos, cp) || !isCJKCodepoint(cp)) {
            return false;
        }
    }
    return true;
}

std::string buildEzPhraseCode(const std::vector<CommittedAtom> &atoms,
                              size_t startIdx, size_t len) {
    if (len < 2 || len > 4 || startIdx + len > atoms.size()) {
        return {};
    }
    for (size_t i = 0; i < len; ++i) {
        const auto &a = atoms[startIdx + i];
        if (!isValidAtomCode(a.code) || !isPureCJK(a.word) ||
            utf8CharCount(a.word) != 1) {
            return {};
        }
    }
    if (len == 2) {
        std::string code = atoms[startIdx].code + atoms[startIdx + 1].code;
        return code.size() <= 6 ? code : std::string{};
    }
    std::string code;
    code.reserve(len);
    for (size_t i = 0; i < len; ++i) {
        code.push_back(atoms[startIdx + i].code[0]);
    }
    return code;
}

std::string EzLearningStore::makeKey(const std::string &first,
                                     const std::string &second) {
    std::string key;
    key.reserve(first.size() + 1 + second.size());
    key.append(first);
    key.push_back('\t');
    key.append(second);
    return key;
}

bool EzLearningStore::load(const std::string &path) {
    namespace fs = std::filesystem;
    stats_.clear();
    bigrams_.clear();
    autoPhraseObs_.clear();
    autoPhrases_.clear();
    autoPhraseSet_.clear();
    seqCounter_ = 0;
    pendingWrites_ = 0;
    dirty_ = false;

    std::error_code ec;
    if (!fs::exists(path, ec)) {
        return !ec;
    }

    std::ifstream in(path);
    if (!in.is_open()) {
        return false;
    }

    std::string line;
    while (std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') {
            line.pop_back();
        }
        if (line.empty()) {
            continue;
        }
        auto parts = splitTabs(line);
        if (parts.size() == 5 && parts[0] == "U") {
            parseStatsEntry(parts[1], parts[2], parts[3], parts[4], stats_,
                            seqCounter_);
        } else if (parts.size() == 5 && parts[0] == "B") {
            parseStatsEntry(parts[1], parts[2], parts[3], parts[4], bigrams_,
                            seqCounter_);
        } else if (parts.size() == 3 && parts[0] == "P") {
            std::string code(parts[1]);
            std::string phrase(parts[2]);
            if (!code.empty() && !phrase.empty()) {
                std::string key = makeKey(code, phrase);
                if (autoPhraseSet_.insert(std::move(key)).second) {
                    autoPhrases_.push_back({std::move(code), std::move(phrase)});
                }
            }
        } else if (parts.size() == 4) {
            // Backward compatibility with Phase 1 4-column TSV format
            parseStatsEntry(parts[0], parts[1], parts[2], parts[3], stats_,
                            seqCounter_);
        }
    }

    return true;
}

bool EzLearningStore::save(const std::string &path) {
    if (!dirty_) {
        return true;
    }

    namespace fs = std::filesystem;
    std::error_code ec;
    fs::path targetPath(path);
    if (targetPath.has_parent_path()) {
        fs::create_directories(targetPath.parent_path(), ec);
        if (ec) {
            return false;
        }
    }

    std::string tmpPath = path + ".tmp";
    {
        std::ofstream out(tmpPath, std::ios::trunc);
        if (!out.is_open()) {
            return false;
        }
        for (const auto &[key, s] : stats_) {
            out << "U\t" << key << '\t' << s.count << '\t' << s.lastUsedSeq
                << '\n';
        }
        for (const auto &[key, s] : bigrams_) {
            out << "B\t" << key << '\t' << s.count << '\t' << s.lastUsedSeq
                << '\n';
        }
        for (const auto &ap : autoPhrases_) {
            out << "P\t" << ap.code << '\t' << ap.phrase << '\n';
        }
        out.flush();
        if (!out.good()) {
            out.close();
            fs::remove(tmpPath, ec);
            return false;
        }
    }

    fs::rename(tmpPath, targetPath, ec);
    if (ec) {
        fs::remove(tmpPath, ec);
        return false;
    }

    dirty_ = false;
    pendingWrites_ = 0;
    return true;
}

void EzLearningStore::recordSelection(const std::string &code,
                                      const std::string &word) {
    if (code.empty() || word.empty()) {
        return;
    }
    ++seqCounter_;
    auto &s = stats_[makeKey(code, word)];
    if (s.count < std::numeric_limits<uint32_t>::max()) {
        ++s.count;
    }
    s.lastUsedSeq = seqCounter_;
    dirty_ = true;
    ++pendingWrites_;
}

void EzLearningStore::recordContext(const std::string &prevWord,
                                    const std::string &curWord) {
    if (prevWord.empty() || curWord.empty()) {
        return;
    }
    ++seqCounter_;
    auto &s = bigrams_[makeKey(prevWord, curWord)];
    if (s.count < std::numeric_limits<uint32_t>::max()) {
        ++s.count;
    }
    s.lastUsedSeq = seqCounter_;
    dirty_ = true;
    ++pendingWrites_;
}

std::vector<AutoPhraseEntry> EzLearningStore::observeConsecutiveAtoms(
    const std::vector<CommittedAtom> &recentAtoms, int threshold,
    const std::function<bool(const std::string &code,
                             const std::string &phrase)> &alreadyExistsFn) {
    std::vector<AutoPhraseEntry> newlyLearned;
    if (threshold < 2) {
        threshold = 2;
    }

    for (size_t len = 2; len <= 4; ++len) {
        if (recentAtoms.size() < len) {
            continue;
        }
        size_t startIdx = recentAtoms.size() - len;
        std::string phraseCode = buildEzPhraseCode(recentAtoms, startIdx, len);
        if (phraseCode.empty()) {
            continue;
        }
        std::string phrase;
        for (size_t i = startIdx; i < recentAtoms.size(); ++i) {
            phrase += recentAtoms[i].word;
        }
        if (alreadyExistsFn && alreadyExistsFn(phraseCode, phrase)) {
            continue;
        }
        std::string key = makeKey(phraseCode, phrase);
        if (autoPhraseSet_.count(key) > 0) {
            continue;
        }
        if (autoPhraseObs_.size() > 2000) {
            for (auto it = autoPhraseObs_.begin(); it != autoPhraseObs_.end();) {
                if (it->second <= 1) {
                    it = autoPhraseObs_.erase(it);
                } else {
                    ++it;
                }
            }
        }
        int obsCount = ++autoPhraseObs_[key];
        if (obsCount >= threshold) {
            autoPhraseObs_.erase(key);
            autoPhraseSet_.insert(key);
            autoPhrases_.push_back({phraseCode, phrase});
            recordSelection(phraseCode, phrase);
            newlyLearned.push_back({std::move(phraseCode), std::move(phrase)});
        }
    }

    return newlyLearned;
}

bool EzLearningStore::shouldFlush(size_t batchThreshold) const {
    return dirty_ && pendingWrites_ >= batchThreshold;
}

std::optional<LearningStats>
EzLearningStore::lookup(const std::string &code,
                        const std::string &word) const {
    auto it = stats_.find(makeKey(code, word));
    if (it == stats_.end()) {
        return std::nullopt;
    }
    return it->second;
}

std::optional<LearningStats>
EzLearningStore::lookupContext(const std::string &prevWord,
                               const std::string &curWord) const {
    auto it = bigrams_.find(makeKey(prevWord, curWord));
    if (it == bigrams_.end()) {
        return std::nullopt;
    }
    return it->second;
}

void EzLearningStore::sortCandidates(const std::string &code,
                                     std::vector<CandidateRankItem> &items,
                                     LearningOrder order,
                                     const std::string &prevWord,
                                     bool useContext) const {
    // Deduplicate candidate words (e.g. legacy user.dict + main.dict both returning the same word)
    std::vector<CandidateRankItem> deduped;
    deduped.reserve(items.size());
    std::unordered_map<std::string, size_t> seenWordIndex;
    seenWordIndex.reserve(items.size());
    for (auto &it : items) {
        auto found = seenWordIndex.find(it.word);
        if (found == seenWordIndex.end()) {
            seenWordIndex.emplace(it.word, deduped.size());
            deduped.push_back(std::move(it));
        } else {
            auto &existing = deduped[found->second];
            if (it.flagPriority < existing.flagPriority) {
                existing.flagPriority = it.flagPriority;
            }
            if (it.dictIndex < existing.dictIndex) {
                existing.dictIndex = it.dictIndex;
            }
            if (!code.empty() && it.code == code && existing.code != code) {
                existing.code = std::move(it.code);
            }
        }
    }
    items = std::move(deduped);

    if (order == LearningOrder::Off) {
        std::stable_sort(items.begin(), items.end(),
                         [](const CandidateRankItem &a,
                            const CandidateRankItem &b) {
                             if (a.flagPriority != b.flagPriority) {
                                 return a.flagPriority < b.flagPriority;
                             }
                             return a.dictIndex < b.dictIndex;
                         });
        return;
    }

    struct Ranked {
        CandidateRankItem item;
        int tier;
        uint32_t count;
        uint64_t lastUsedSeq;
    };

    std::vector<Ranked> ranked;
    ranked.reserve(items.size());
    for (auto &it : items) {
        if (it.flagPriority == 0) {
            ranked.push_back({std::move(it), 0, 0, 0});
            continue;
        }
        if (useContext && !prevWord.empty()) {
            auto ctx = lookupContext(prevWord, it.word);
            if (ctx.has_value()) {
                ranked.push_back(
                    {std::move(it), 1, ctx->count, ctx->lastUsedSeq});
                continue;
            }
        }
        const std::string &lookupCode = code.empty() ? it.code : code;
        auto found = lookup(lookupCode, it.word);
        if (found.has_value()) {
            ranked.push_back(
                {std::move(it), 2, found->count, found->lastUsedSeq});
        } else if (it.flagPriority == 1) {
            ranked.push_back({std::move(it), 3, 0, 0});
        } else {
            ranked.push_back({std::move(it), 4, 0, 0});
        }
    }

    std::stable_sort(ranked.begin(), ranked.end(),
                     [order](const Ranked &a, const Ranked &b) {
                         if (a.tier != b.tier) {
                             return a.tier < b.tier;
                         }
                         if (a.tier == 1 || a.tier == 2) {
                             if (order == LearningOrder::MRU) {
                                 if (a.lastUsedSeq != b.lastUsedSeq) {
                                     return a.lastUsedSeq > b.lastUsedSeq;
                                 }
                                 if (a.count != b.count) {
                                     return a.count > b.count;
                                 }
                             } else if (order == LearningOrder::Frequency) {
                                 if (a.count != b.count) {
                                     return a.count > b.count;
                                 }
                                 if (a.lastUsedSeq != b.lastUsedSeq) {
                                     return a.lastUsedSeq > b.lastUsedSeq;
                                 }
                             }
                         }
                         return a.item.dictIndex < b.item.dictIndex;
                     });

    for (size_t i = 0; i < ranked.size(); ++i) {
        items[i] = std::move(ranked[i].item);
    }
}

} // namespace fcitx
