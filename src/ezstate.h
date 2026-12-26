#ifndef EZSTATE_H
#define EZSTATE_H

#include "ezlearning.h"
#include <fcitx/inputcontext.h>
#include <fcitx/inputpanel.h>
#include <fcitx/candidatelist.h>
#include <fcitx-utils/key.h>
#include <libime/table/tablebaseddictionary.h>
#include <memory>
#include <string>
#include <vector>

namespace fcitx {

enum class EzMode { IDLE, CODING, SHOWING, ENGLISH };

class EzEngine;

class EzCandidateWord : public CandidateWord {
public:
    EzCandidateWord(EzEngine *engine, std::string code, Text text,
                    std::string commit);

    void select(InputContext *inputContext) const override;

    const std::string &commitWord() const { return commit_; }

private:
    EzEngine *engine_;
    std::string code_;
    std::string commit_;
};

class EzState : public InputContextProperty {
public:
    EzState(EzEngine *engine, InputContext *ic);
    ~EzState() = default;

    void keyEvent(KeyEvent &event);
    void onCandidateCommitted(const std::string &code, const std::string &word);
    void clearComposition();
    void clearContext();
    void reset();
    void release();

private:
    void updatePreedit();
    bool shouldShowRadicalHint() const;
    void updateRadicalHint();
    bool showCandidates(bool updateHint = false);
    void selectCandidate(int idx);
    void selectHighlightedCandidate();
    void clearNoMatchHint();
    void commitBuffer();
    bool isInputCode(uint32_t c) const;

    EzEngine *engine_;
    InputContext *ic_;
    EzMode mode_ = EzMode::IDLE;
    std::string code_;
    std::string lastCommittedWord_;
    std::vector<CommittedAtom> recentChars_;
};

} // namespace fcitx

#endif
