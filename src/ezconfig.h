#ifndef EZCONFIG_H
#define EZCONFIG_H

#include <fcitx-config/configuration.h>
#include <fcitx-config/enum.h>
#include <fcitx-config/option.h>

namespace fcitx {

FCITX_CONFIG_ENUM(EzLearningMode, Off, MRU, Frequency)

FCITX_CONFIGURATION(
    EzConfig,
    Option<int, IntConstrain> pageSize{
        this, "PageSize", "每頁候選字數", 10, IntConstrain(3, 10)};
    Option<bool> commitOnNextCode{
        this, "CommitOnNextCode", "選字時續打字根自動頂字上屏", true};
    Option<EzLearningMode> learningMode{
        this, "LearningMode", "動態學詞排序模式", EzLearningMode::MRU};
    Option<bool> livePreview{
        this, "LivePreview", "輸入字根時即時顯示候選預覽", false};
    Option<bool> showNoMatchHint{
        this, "ShowNoMatchHint", "無符合字詞時顯示提示", true};);

} // namespace fcitx

#endif
