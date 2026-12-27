#include "ezstate.h"
#include "ezengine.h"
#include "ezradical.h"
#include <fcitx-utils/keysym.h>
#include <fcitx-utils/utf8.h>
#include <fcitx/inputpanel.h>
#include <fcitx/candidatelist.h>
#include <libime/table/tablebaseddictionary.h>
#include <libime/table/tableoptions.h>
#include <vector>
#include <algorithm>

namespace fcitx {

namespace {

int digitFromSym(KeySym sym) {
    if (sym >= FcitxKey_1 && sym <= FcitxKey_9) {
        return sym - FcitxKey_1;
    }
    if (sym == FcitxKey_0) {
        return 9;
    }
    if (sym >= FcitxKey_KP_1 && sym <= FcitxKey_KP_9) {
        return sym - FcitxKey_KP_1;
    }
    if (sym == FcitxKey_KP_0) {
        return 9;
    }
    return -1;
}

const std::vector<Key> selectionKeys = {
    Key(FcitxKey_1), Key(FcitxKey_2), Key(FcitxKey_3), Key(FcitxKey_4),
    Key(FcitxKey_5), Key(FcitxKey_6), Key(FcitxKey_7), Key(FcitxKey_8),
    Key(FcitxKey_9), Key(FcitxKey_0),
};

} // namespace

EzCandidateWord::EzCandidateWord(EzEngine *engine, std::string code, Text text,
                                 std::string commit)
    : engine_(engine), code_(std::move(code)), commit_(std::move(commit)) {
    setText(std::move(text));
}

void EzCandidateWord::select(InputContext *inputContext) const {
    auto *engine = engine_;
    std::string code = code_;
    std::string commit = commit_;
    if (auto *state = inputContext->propertyFor(&engine->factory())) {
        state->onCandidateCommitted(code, commit);
    } else {
        engine->learnWord(code, commit);
        inputContext->commitString(commit);
    }
}

EzState::EzState(EzEngine *engine, InputContext *ic)
    : engine_(engine), ic_(ic) {}

void EzState::clearComposition() {
    mode_ = EzMode::IDLE;
    code_.clear();
    ic_->inputPanel().reset();
    ic_->updatePreedit();
    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
}

void EzState::clearContext() {
    lastCommittedWord_.clear();
    recentChars_.clear();
}

void EzState::reset() {
    clearComposition();
    clearContext();
}

void EzState::onCandidateCommitted(const std::string &code,
                                   const std::string &word) {
    std::string prevWord = lastCommittedWord_;
    if (isPureCJK(word)) {
        if (utf8CharCount(word) == 1 && !code.empty() && code.size() <= 2 &&
            code[0] != '\\' && code[0] != '/') {
            recentChars_.push_back({code, word});
            if (recentChars_.size() > 4) {
                recentChars_.erase(recentChars_.begin());
            }
        } else {
            recentChars_.clear();
        }
        engine_->recordCommittedWord(code, word, prevWord, recentChars_);
        lastCommittedWord_ = word;
    } else {
        engine_->recordCommittedWord(code, word, "", {});
        clearContext();
    }
    ic_->commitString(word);
    clearComposition();
}

void EzState::release() {
    reset();
}

bool EzState::isInputCode(uint32_t c) const {
    auto *dict = engine_->dictionary();
    return dict && dict->isInputCode(c);
}

void EzState::updatePreedit() {
    auto &inputPanel = ic_->inputPanel();
    if (mode_ == EzMode::ENGLISH && !code_.empty()) {
        Text preedit(code_);
        preedit.setCursor(preedit.textLength());
        if (ic_->capabilityFlags().test(CapabilityFlag::Preedit)) {
            inputPanel.setClientPreedit(preedit);
        } else {
            inputPanel.setPreedit(preedit);
        }
        inputPanel.setAuxDown(Text("英文模式（Enter/Space 送出，Esc 取消）"));
        ic_->updatePreedit();
        ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
        return;
    }
    if ((mode_ == EzMode::CODING || mode_ == EzMode::SHOWING) &&
        !code_.empty()) {
        std::string hintText =
            (code_.size() > 1 && code_[0] == '\\')
                ? codeToZhuyin(code_)
                : codeToRadicals(code_);
        Text preedit(hintText);
        preedit.setCursor(preedit.textLength());
        if (ic_->capabilityFlags().test(CapabilityFlag::Preedit)) {
            inputPanel.setClientPreedit(preedit);
        } else {
            inputPanel.setPreedit(preedit);
        }
        if (mode_ == EzMode::CODING && *engine_->config().livePreview) {
            if (!showCandidates()) {
                inputPanel.setCandidateList(nullptr);
                ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
            }
        }
    } else {
        inputPanel.setPreedit(Text());
        inputPanel.setClientPreedit(Text());
    }
    ic_->updatePreedit();
}

bool EzState::shouldShowRadicalHint() const {
    switch (*engine_->config().radicalHintMode) {
    case EzRadicalHintMode::Off:
        return false;
    case EzRadicalHintMode::ReverseLookup:
        return code_.size() > 1 && code_[0] == '\\';
    case EzRadicalHintMode::Always:
        return true;
    }
    return false;
}

void EzState::updateRadicalHint() {
    if (mode_ != EzMode::SHOWING) {
        return;
    }
    auto &inputPanel = ic_->inputPanel();
    if (!shouldShowRadicalHint()) {
        if (!inputPanel.auxDown().empty()) {
            inputPanel.setAuxDown(Text());
            ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
        }
        return;
    }
    auto cl = inputPanel.candidateList();
    if (!cl || cl->size() <= 0) {
        if (!inputPanel.auxDown().empty()) {
            inputPanel.setAuxDown(Text());
            ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
        }
        return;
    }
    int idx = cl->cursorIndex();
    if (idx < 0 || idx >= cl->size()) {
        idx = 0;
    }
    const std::string &word =
        static_cast<const EzCandidateWord *>(&cl->candidate(idx))->commitWord();
    std::string hint = formatRadicalHint(
        word, [this](const std::string &ch) {
            return engine_->lookupCharCode(ch);
        });
    inputPanel.setAuxDown(hint.empty() ? Text() : Text(hint));
    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
}

void EzState::clearNoMatchHint() {
    auto &inputPanel = ic_->inputPanel();
    if (!inputPanel.auxDown().empty()) {
        inputPanel.setAuxDown(Text());
        ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
    }
}

bool EzState::showCandidates(bool updateHint) {
    auto *dict = engine_->dictionary();
    if (!dict || code_.empty()) {
        return false;
    }

    std::vector<CandidateRankItem> matches;
    dict->matchWords(code_, libime::TableMatchMode::Exact,
        [&matches](std::string_view code, std::string_view word,
                   uint32_t index, libime::PhraseFlag flag) {
            int priority = 2;
            switch (flag) {
            case libime::PhraseFlag::User: priority = 0; break;
            case libime::PhraseFlag::Auto: priority = 1; break;
            default: priority = 2; break;
            }
            matches.push_back(
                {std::string(code), std::string(word), index, priority});
            return true;
        });

    bool isBackslashLookup = code_.size() > 1 && code_[0] == '\\';
    if (isBackslashLookup) {
        if (auto *zdict = engine_->zhuyinDictionary()) {
            uint32_t baseOffset = 0;
            for (const auto &m : matches) {
                if (m.dictIndex + 1 > baseOffset) {
                    baseOffset = m.dictIndex + 1;
                }
            }
            zdict->matchWords(code_, libime::TableMatchMode::Exact,
                [&matches, baseOffset](std::string_view code,
                                       std::string_view word,
                                       uint32_t index,
                                       libime::PhraseFlag) {
                    matches.push_back({std::string(code), std::string(word),
                                       baseOffset + index, 2});
                    return true;
                });
        }
    }

    // Dynamic phrase-slice fallback (replaces ~435k static redundant slice entries)
    if (matches.empty()) {
        size_t pos1Based = 0;
        auto prefixes = phraseSlicePrefixes(code_, pos1Based);
        uint32_t seq = 0;
        for (const auto &prefix : prefixes) {
            dict->matchWords(prefix, libime::TableMatchMode::Exact,
                [&](std::string_view, std::string_view word, uint32_t,
                    libime::PhraseFlag) {
                    if (utf8CharCount(word) >= 2) {
                        std::string ch = utf8CharAt(word, pos1Based - 1);
                        if (!ch.empty()) {
                            matches.push_back({code_, std::move(ch), seq++, 2});
                        }
                    }
                    return true;
                });
        }
    }

    if (matches.empty()) {
        return false;
    }

    engine_->learningStore().sortCandidates(
        code_, matches, engine_->learningOrder(), lastCommittedWord_,
        *engine_->config().contextRanking);

    int pageSize = std::clamp(*engine_->config().pageSize, 3, 10);
    std::vector<Key> pageKeys(
        selectionKeys.begin(),
        selectionKeys.begin() + std::min<size_t>(pageSize, selectionKeys.size()));

    bool showRadical = shouldShowRadicalHint();

    auto candidateList = std::make_unique<CommonCandidateList>();
    for (const auto &m : matches) {
        Text text;
        text.append(m.word);
        if (m.code != code_) {
            text.append(" ");
            text.append(m.code);
        }
        candidateList->append<EzCandidateWord>(engine_, code_, text, m.word);
    }

    candidateList->setSelectionKey(pageKeys);
    candidateList->setPageSize(pageSize);
    candidateList->setCursorIncludeUnselected(false);
    candidateList->setCursorKeepInSamePage(false);
    candidateList->setGlobalCursorIndex(0);

    auto &inputPanel = ic_->inputPanel();
    if ((updateHint || mode_ == EzMode::SHOWING) && showRadical) {
        std::string hint = formatRadicalHint(
            matches[0].word, [this](const std::string &ch) {
                return engine_->lookupCharCode(ch);
            });
        inputPanel.setAuxDown(hint.empty() ? Text() : Text(hint));
    } else {
        inputPanel.setAuxDown(Text());
    }
    inputPanel.setCandidateList(std::move(candidateList));
    // Single coalesced UI redraw for candidates + radical hint
    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
    return true;
}

void EzState::selectCandidate(int idx) {
    auto &inputPanel = ic_->inputPanel();
    auto cl = inputPanel.candidateList();
    if (!cl || idx < 0 || idx >= cl->size()) {
        return;
    }

    cl->candidate(idx).select(ic_);
}

void EzState::selectHighlightedCandidate() {
    auto cl = ic_->inputPanel().candidateList();
    if (!cl || cl->size() <= 0) {
        return;
    }
    int idx = cl->cursorIndex();
    if (idx < 0 || idx >= cl->size()) {
        idx = 0;
    }
    cl->candidate(idx).select(ic_);
}

void EzState::commitBuffer() {
    if (!code_.empty()) {
        ic_->commitString(code_);
    }
    reset();
}

void EzState::keyEvent(KeyEvent &event) {
    auto chr = Key::keySymToUnicode(event.key().sym());
    // Normalize typographic apostrophe variants to ASCII apostrophe
    if (chr == 0x02BC || chr == 0x2019 || chr == 0x2018) {
        chr = 0x0027;
    }

    // Alt+number: select candidate in SHOWING mode
    if (mode_ == EzMode::SHOWING &&
        event.key().states().test(KeyState::Alt) &&
        !event.key().states().test(KeyState::Ctrl)) {
        int idx = digitFromSym(event.key().sym());
        if (idx >= 0) {
            selectCandidate(idx);
            event.filterAndAccept();
            return;
        }
    }

    // Ignore shortcuts with Ctrl, Alt, Super, Hyper, or Meta modifiers
    if (event.key().states().testAny(KeyStates{
            KeyState::Ctrl, KeyState::Alt, KeyState::Super,
            KeyState::Super2, KeyState::Hyper, KeyState::Meta})) {
        return;
    }

    // Temporary English mixed mode
    if (mode_ == EzMode::ENGLISH) {
        if (event.key().check(FcitxKey_Escape)) {
            reset();
            event.filterAndAccept();
            return;
        }
        if (event.key().check(FcitxKey_BackSpace)) {
            if (!code_.empty()) {
                code_.pop_back();
            }
            if (code_.empty()) {
                clearComposition();
            } else {
                updatePreedit();
            }
            event.filterAndAccept();
            return;
        }
        if (event.key().check(FcitxKey_Return) ||
            event.key().check(FcitxKey_KP_Enter)) {
            if (!code_.empty()) {
                ic_->commitString(code_);
            }
            reset();
            event.filterAndAccept();
            return;
        }
        if (event.key().check(FcitxKey_space) ||
            event.key().check(FcitxKey_KP_Space)) {
            ic_->commitString(code_ + " ");
            reset();
            event.filterAndAccept();
            return;
        }
        if (isTempEnglishChar(chr)) {
            code_.push_back(static_cast<char>(chr));
            updatePreedit();
            event.filterAndAccept();
            return;
        }
        // Any other unhandled key commits the English buffer and passes through
        if (!code_.empty()) {
            ic_->commitString(code_);
        }
        reset();
        return;
    }

    if (mode_ == EzMode::IDLE && *engine_->config().tempEnglishMode &&
        isTempEnglishTrigger(chr)) {
        clearContext();
        code_.assign(1, static_cast<char>(chr));
        mode_ = EzMode::ENGLISH;
        updatePreedit();
        event.filterAndAccept();
        return;
    }

    // Handle valid input characters (radical keys)
    if (chr && isInputCode(chr)) {
        auto str = utf8::UCS4ToUTF8(chr);
        clearNoMatchHint();

        if (mode_ == EzMode::IDLE || mode_ == EzMode::CODING) {
            code_ += str;
            mode_ = EzMode::CODING;
            updatePreedit();
            event.filterAndAccept();
            return;
        }

        if (mode_ == EzMode::SHOWING) {
            // Numbers within current page size select candidates in SHOWING mode
            int idx = digitFromSym(event.key().sym());
            auto cl = ic_->inputPanel().candidateList();
            if (idx >= 0 && cl && idx < cl->size() &&
                !event.key().hasModifier()) {
                selectCandidate(idx);
                event.filterAndAccept();
                return;
            }
            // Other valid chars: commit highlighted candidate (or raw code) and start new code
            if (*engine_->config().commitOnNextCode) {
                selectHighlightedCandidate();
            } else {
                commitBuffer();
            }
            code_ = str;
            mode_ = EzMode::CODING;
            updatePreedit();
            event.filterAndAccept();
            return;
        }
    }

    // Cursor & page navigation in SHOWING mode
    if (mode_ == EzMode::SHOWING) {
        auto cl = ic_->inputPanel().candidateList();
        if (cl) {
            if (event.key().check(FcitxKey_Right) ||
                event.key().check(FcitxKey_Down) ||
                event.key().check(FcitxKey_Tab)) {
                if (auto *movable = cl->toCursorMovable()) {
                    movable->nextCandidate();
                    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
                    updateRadicalHint();
                }
                event.filterAndAccept();
                return;
            }
            if (event.key().check(FcitxKey_Left) ||
                event.key().check(FcitxKey_Up) ||
                event.key().check(FcitxKey_ISO_Left_Tab) ||
                event.key().check(FcitxKey_Tab, KeyState::Shift)) {
                if (auto *movable = cl->toCursorMovable()) {
                    movable->prevCandidate();
                    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
                    updateRadicalHint();
                }
                event.filterAndAccept();
                return;
            }
            if (event.key().check(FcitxKey_Page_Down) ||
                event.key().check(FcitxKey_KP_Page_Down)) {
                if (auto *pageable = cl->toPageable()) {
                    if (pageable->hasNext()) {
                        pageable->next();
                    } else {
                        pageable->setPage(0);
                    }
                    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
                    updateRadicalHint();
                }
                event.filterAndAccept();
                return;
            }
            if (event.key().check(FcitxKey_Page_Up) ||
                event.key().check(FcitxKey_KP_Page_Up)) {
                if (auto *pageable = cl->toPageable()) {
                    if (pageable->hasPrev()) {
                        pageable->prev();
                    } else if (pageable->totalPages() > 0) {
                        pageable->setPage(pageable->totalPages() - 1);
                    }
                    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
                    updateRadicalHint();
                }
                event.filterAndAccept();
                return;
            }
        }
    }

    // Space key
    if (event.key().check(FcitxKey_space) || event.key().check(FcitxKey_KP_Space)) {
        if (mode_ == EzMode::CODING) {
            if (showCandidates(true)) {
                mode_ = EzMode::SHOWING;
                // Keep preedit visible during SHOWING mode so clients (e.g.
                // Gemini in Chrome side panel) do not reset composition when
                // preedit is cleared before committing a candidate.
            } else if (*engine_->config().showNoMatchHint) {
                ic_->inputPanel().setAuxDown(Text("無符合字詞"));
                ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
            }
            event.filterAndAccept();
            return;
        }
        if (mode_ == EzMode::SHOWING) {
            auto cl = ic_->inputPanel().candidateList();
            if (cl) {
                auto *pageable = cl->toPageable();
                if (pageable) {
                    if (pageable->hasNext()) {
                        pageable->next();
                    } else {
                        pageable->setPage(0);
                    }
                    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
                    updateRadicalHint();
                }
            }
            event.filterAndAccept();
            return;
        }
        // IDLE: let Space pass through
    }

    // Escape
    if (event.key().check(FcitxKey_Escape)) {
        if (mode_ != EzMode::IDLE) {
            reset();
            event.filterAndAccept();
            return;
        }
    }

    // BackSpace
    if (event.key().check(FcitxKey_BackSpace)) {
        if (mode_ == EzMode::CODING && !code_.empty()) {
            clearNoMatchHint();
            auto len = utf8::lengthValidated(code_);
            if (len > 0 && len != utf8::INVALID_LENGTH) {
                auto byteLen = utf8::ncharByteLength(code_.begin(), len - 1);
                code_.erase(byteLen);
            }
            if (code_.empty()) {
                mode_ = EzMode::IDLE;
                ic_->inputPanel().setCandidateList(nullptr);
                ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
            }
            updatePreedit();
            event.filterAndAccept();
            return;
        }
        if (mode_ == EzMode::SHOWING) {
            mode_ = EzMode::CODING;
            clearNoMatchHint();
            if (!*engine_->config().livePreview) {
                ic_->inputPanel().setCandidateList(nullptr);
                ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
            }
            updatePreedit();
            event.filterAndAccept();
            return;
        }
    }

    // Return: commit raw buffer in CODING, select highlighted candidate in SHOWING
    if (event.key().check(FcitxKey_Return) || event.key().check(FcitxKey_KP_Enter)) {
        if (mode_ == EzMode::CODING) {
            commitBuffer();
            event.filterAndAccept();
            return;
        }
        if (mode_ == EzMode::SHOWING) {
            selectHighlightedCandidate();
            event.filterAndAccept();
            return;
        }
    }

    // Unhandled non-modifier keys in IDLE mode break CJK context continuity
    if (mode_ == EzMode::IDLE) {
        clearContext();
    }
}

} // namespace fcitx
