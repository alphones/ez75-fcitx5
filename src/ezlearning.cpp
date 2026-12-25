#include "ezlearning.h"

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <limits>
#include <string_view>

namespace fcitx {

std::string EzLearningStore::makeKey(const std::string &code,
                                     const std::string &word) {
    std::string key;
    key.reserve(code.size() + 1 + word.size());
    key.append(code);
    key.push_back('\t');
    key.append(word);
    return key;
}

bool EzLearningStore::load(const std::string &path) {
    namespace fs = std::filesystem;
    stats_.clear();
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
        // Format: code \t word \t count \t lastUsedSeq
        auto lastTab = line.rfind('\t');
        if (lastTab == std::string::npos) {
            continue;
        }
        auto secondLastTab = line.rfind('\t', lastTab - 1);
        if (secondLastTab == std::string::npos || secondLastTab == 0) {
            continue;
        }
        auto firstTab = line.find('\t');
        if (firstTab == std::string::npos || firstTab >= secondLastTab) {
            continue;
        }

        std::string code = line.substr(0, firstTab);
        std::string word =
            line.substr(firstTab + 1, secondLastTab - firstTab - 1);
        std::string countStr =
            line.substr(secondLastTab + 1, lastTab - secondLastTab - 1);
        std::string seqStr = line.substr(lastTab + 1);

        if (code.empty() || word.empty()) {
            continue;
        }

        try {
            unsigned long countVal = std::stoul(countStr);
            unsigned long long seqVal = std::stoull(seqStr);
            if (countVal > std::numeric_limits<uint32_t>::max()) {
                countVal = std::numeric_limits<uint32_t>::max();
            }
            LearningStats s{static_cast<uint32_t>(countVal),
                            static_cast<uint64_t>(seqVal)};
            stats_[makeKey(code, word)] = s;
            if (s.lastUsedSeq > seqCounter_) {
                seqCounter_ = s.lastUsedSeq;
            }
        } catch (const std::exception &) {
            continue;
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
            out << key << '\t' << s.count << '\t' << s.lastUsedSeq << '\n';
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

void EzLearningStore::sortCandidates(const std::string &code,
                                     std::vector<CandidateRankItem> &items,
                                     LearningOrder order) const {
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
        const std::string &lookupCode = code.empty() ? it.code : code;
        auto found = lookup(lookupCode, it.word);
        if (it.flagPriority == 0) {
            ranked.push_back({std::move(it), 0, 0, 0});
        } else if (found.has_value()) {
            ranked.push_back(
                {std::move(it), 1, found->count, found->lastUsedSeq});
        } else if (it.flagPriority == 1) {
            ranked.push_back({std::move(it), 2, 0, 0});
        } else {
            ranked.push_back({std::move(it), 3, 0, 0});
        }
    }

    std::stable_sort(ranked.begin(), ranked.end(),
                     [order](const Ranked &a, const Ranked &b) {
                         if (a.tier != b.tier) {
                             return a.tier < b.tier;
                         }
                         if (a.tier == 1) {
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
