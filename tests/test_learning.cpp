#include "ezlearning.h"

#include <cassert>
#include <cstdio>
#include <filesystem>
#include <iostream>
#include <string>
#include <vector>

using fcitx::CandidateRankItem;
using fcitx::EzLearningStore;
using fcitx::LearningOrder;

namespace {

std::vector<CandidateRankItem> makeSampleItems() {
    return {
        {"ab", "甲", 10, 2},
        {"ab", "乙", 20, 2},
        {"ab", "丙", 30, 2},
        {"ab", "丁", 40, 1}, // legacy Auto without TSV stats
        {"ab", "戊", 50, 0}, // PhraseFlag::User
    };
}

void testMRUAndFrequency() {
    EzLearningStore store;
    // Select 丙 once (seq=1), 乙 twice (seq=2,3), 丙 once more? No, select 乙 3x then 丙 1x.
    store.recordSelection("ab", "乙"); // count=1, seq=1
    store.recordSelection("ab", "乙"); // count=2, seq=2
    store.recordSelection("ab", "乙"); // count=3, seq=3
    store.recordSelection("ab", "丙"); // count=1, seq=4

    // MRU: User(戊) -> learned by lastUsedSeq DESC (丙, 乙) -> legacy Auto(丁) -> main(甲)
    auto mruItems = makeSampleItems();
    store.sortCandidates("ab", mruItems, LearningOrder::MRU);
    assert(mruItems[0].word == "戊");
    assert(mruItems[1].word == "丙");
    assert(mruItems[2].word == "乙");
    assert(mruItems[3].word == "丁");
    assert(mruItems[4].word == "甲");

    // Frequency: User(戊) -> learned by count DESC (乙, 丙) -> legacy Auto(丁) -> main(甲)
    auto freqItems = makeSampleItems();
    store.sortCandidates("ab", freqItems, LearningOrder::Frequency);
    assert(freqItems[0].word == "戊");
    assert(freqItems[1].word == "乙");
    assert(freqItems[2].word == "丙");
    assert(freqItems[3].word == "丁");
    assert(freqItems[4].word == "甲");

    // Off: strict (flagPriority ASC, dictIndex ASC) => 戊, 丁, 甲, 乙, 丙
    auto offItems = makeSampleItems();
    store.sortCandidates("ab", offItems, LearningOrder::Off);
    assert(offItems[0].word == "戊");
    assert(offItems[1].word == "丁");
    assert(offItems[2].word == "甲");
    assert(offItems[3].word == "乙");
    assert(offItems[4].word == "丙");
}

void testFlushThresholdAndPersistence() {
    namespace fs = std::filesystem;
    fs::path tmpDir = fs::temp_directory_path() / "ez75_learning_test";
    fs::remove_all(tmpDir);
    std::string path = (tmpDir / "nested" / "ez75-learning.tsv").string();

    EzLearningStore store;
    assert(store.load(path)); // missing file succeeds cleanly
    assert(!store.isDirty());
    assert(!store.shouldFlush(3));

    store.recordSelection("ab", "甲");
    store.recordSelection("ab", "甲");
    assert(store.isDirty());
    assert(!store.shouldFlush(3));

    store.recordSelection("ab", "乙");
    assert(store.shouldFlush(3));
    assert(store.save(path));
    assert(!store.isDirty());
    assert(!store.shouldFlush(1));

    // Reload into a fresh store and confirm sequence counter continues monotonically
    EzLearningStore reloaded;
    assert(reloaded.load(path));
    assert(reloaded.size() == 2);

    auto statsA = reloaded.lookup("ab", "甲");
    auto statsB = reloaded.lookup("ab", "乙");
    assert(statsA.has_value() && statsA->count == 2 && statsA->lastUsedSeq == 2);
    assert(statsB.has_value() && statsB->count == 1 && statsB->lastUsedSeq == 3);

    reloaded.recordSelection("ab", "丙");
    auto statsC = reloaded.lookup("ab", "丙");
    assert(statsC.has_value() && statsC->count == 1 && statsC->lastUsedSeq == 4);

    // Ensure MRU puts 丙 ahead of 乙 and 甲 after reload
    std::vector<CandidateRankItem> items = {
        {"ab", "甲", 10, 2},
        {"ab", "乙", 20, 2},
        {"ab", "丙", 30, 2},
    };
    reloaded.sortCandidates("ab", items, LearningOrder::MRU);
    assert(items[0].word == "丙");
    assert(items[1].word == "乙");
    assert(items[2].word == "甲");

    // Ensure no leftover .tmp file after atomic rename
    assert(!fs::exists(path + ".tmp"));

    fs::remove_all(tmpDir);
}

void testEmptyOrCorruptLinesIgnored() {
    namespace fs = std::filesystem;
    fs::path tmpFile = fs::temp_directory_path() / "ez75_corrupt_test.tsv";
    {
        std::FILE *fp = std::fopen(tmpFile.c_str(), "w");
        assert(fp != nullptr);
        std::fputs("\n", fp);
        std::fputs("bad_line_without_tabs\n", fp);
        std::fputs("ab\t字\tnotanumber\t1\n", fp);
        std::fputs("cd\t詞\t5\t9\n", fp);
        std::fclose(fp);
    }

    EzLearningStore store;
    assert(store.load(tmpFile.string()));
    assert(store.size() == 1);
    auto s = store.lookup("cd", "詞");
    assert(s.has_value() && s->count == 5 && s->lastUsedSeq == 9);

    fs::remove(tmpFile);
}

} // namespace

int main() {
    testMRUAndFrequency();
    testFlushThresholdAndPersistence();
    testEmptyOrCorruptLinesIgnored();
    std::cout << "All ez75 learning unit tests passed.\n";
    return 0;
}
