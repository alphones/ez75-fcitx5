#ifndef EZCONFIG_H
#define EZCONFIG_H

#include <fcitx-config/configuration.h>
#include <fcitx-config/enum.h>
#include <fcitx-config/option.h>

namespace fcitx {

FCITX_CONFIG_ENUM(EzLearningMode, Off, MRU, Frequency)
FCITX_CONFIG_ENUM(EzRadicalHintMode, Off, ReverseLookup, Always)
FCITX_CONFIG_ENUM(EzSentenceMode, Off, ContinuousStream)

FCITX_CONFIGURATION(
    EzConfig,
    Option<EzSentenceMode> sentenceMode{
        this, "SentenceMode", "輸入模式",
        EzSentenceMode::ContinuousStream};
    Option<int, IntConstrain> pageSize{
        this, "PageSize", "每頁候選字數", 10, IntConstrain(3, 10)};
    Option<bool> commitOnNextCode{
        this, "CommitOnNextCode", "選字時續打字根自動頂字上屏", true};
    Option<EzLearningMode> learningMode{
        this, "LearningMode", "動態學詞排序模式", EzLearningMode::MRU};
    Option<bool> livePreview{
        this, "LivePreview", "輸入字根時即時顯示候選預覽", false};
    Option<bool> showNoMatchHint{
        this, "ShowNoMatchHint", "無符合字詞時顯示提示", true};
    Option<bool> contextRanking{
        this, "ContextRanking", "啟用上下文關聯排序（Bigram）", true};
    Option<bool> autoPhrase{
        this, "AutoPhrase", "自動學習連續輸入的新詞（2–4字）", true};
    Option<int, IntConstrain> autoPhraseThreshold{
        this, "AutoPhraseThreshold", "自動學新詞觸發次數門檻", 2,
        IntConstrain(2, 5)};
    Option<bool> tempEnglishMode{
        this, "TempEnglishMode", "大寫字母啟動臨時英文混打模式", true};
    Option<EzRadicalHintMode> radicalHintMode{
        this, "RadicalHintMode", "字根反查提示模式", EzRadicalHintMode::Off};);

} // namespace fcitx

#endif
