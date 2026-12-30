#ifndef EZSTATE_H
#define EZSTATE_H

#include "ezengine_core.h"
#include <fcitx/inputcontext.h>
#include <fcitx/inputcontextproperty.h>
#include <cstddef>
#include <cstdint>

namespace fcitx {

class EzEngine;

class EzState : public InputContextProperty {
public:
    EzState(EzEngine *engine, InputContext *ic);
    ~EzState() override = default;

    void keyEvent(KeyEvent &event);
    void selectCandidateAt(size_t indexInPage);
    void pageTurn(bool next);
    void reset();
    void release();

private:
    void syncConfig();
    void applyResult(const ez75::EzProcessResult &res);
    void renderUi(const ez75::EzUiSnapshot &ui);

    EzEngine *engine_;
    InputContext *ic_;
    ez75::EzCoreEngine core_;
    uint64_t syncedConfigVersion_ = 0;
};

} // namespace fcitx

#endif
