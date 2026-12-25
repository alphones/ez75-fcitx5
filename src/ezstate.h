#ifndef EZSTATE_H
#define EZSTATE_H

#include <fcitx/inputcontext.h>
#include <fcitx/inputpanel.h>
#include <fcitx/candidatelist.h>
#include <fcitx-utils/key.h>
#include <libime/table/tablebaseddictionary.h>
#include <memory>
#include <string>
#include <vector>

namespace fcitx {

enum class EzMode { IDLE, CODING, SHOWING };

class EzEngine;

class EzCandidateWord : public CandidateWord {
public:
    EzCandidateWord(Text text, std::string commit)
        : commit_(std::move(commit)) {
        setText(std::move(text));
    }

    void select(InputContext *inputContext) const override {
        inputContext->commitString(commit_);
    }

    const std::string &commitWord() const { return commit_; }

private:
    std::string commit_;
};

class EzState : public InputContextProperty {
public:
    EzState(EzEngine *engine, InputContext *ic);
    ~EzState() = default;

    void keyEvent(KeyEvent &event);
    void reset();
    void release();

private:
    void updatePreedit();
    void showCandidates();
    void selectCandidate(int idx);
    void commitBuffer();
    bool isInputCode(uint32_t c) const;

    EzEngine *engine_;
    InputContext *ic_;
    EzMode mode_ = EzMode::IDLE;
    std::string code_;
    std::shared_ptr<CandidateList> candidateList_;
};

} // namespace fcitx

#endif
