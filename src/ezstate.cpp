#include "ezstate.h"
#include "ezengine.h"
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

namespace {

const char *radicalForCode(char c) {
    switch (c) {
    case '\\': return "的";
    case ',':  return "／";
    case '-':  return "ㄦ";
    case '.':  return "＼";
    case '/':  return "ㄥ";
    case '0':  return "鳥";
    case '1':  return "│";
    case '2':  return "車";
    case '3':  return "糸";
    case '4':  return "言";
    case '5':  return "貝";
    case '6':  return "雨";
    case '7':  return "ㄇ";
    case '8':  return "八";
    case '9':  return "耳";
    case 'a':  return "日";
    case 'b':  return "月";
    case 'c':  return "金";
    case 'd':  return "木";
    case 'e':  return "水";
    case 'f':  return "火";
    case 'g':  return "土";
    case 'h':  return "竹";
    case 'i':  return "戈";
    case 'j':  return "十";
    case 'k':  return "大";
    case 'l':  return "中";
    case 'm':  return "一";
    case 'n':  return "弓";
    case 'o':  return "人";
    case 'p':  return "心";
    case 'q':  return "手";
    case 'r':  return "口";
    case 's':  return "尸";
    case 't':  return "廾";
    case 'u':  return "山";
    case 'v':  return "女";
    case 'w':  return "田";
    case 'x':  return "又";
    case 'y':  return "、";
    case 'z':  return "Ｚ";
    case '[':  return "匚";
    case '`':  return "ㄏ";
    case ']':  return "】";
    case '=':  return "母";
    case ';':  return "寸";
    case '\'': return "Ｌ";
    case '!':  return "！";
    case '#':  return "＃";
    case '?':  return "？";
    case '$':  return "＄";
    case '*':  return "＊";
    case '^':  return "︿";
    case '(':  return "（";
    case ')':  return "）";
    case '+':  return "＋";
    case '{':  return "【";
    case '}':  return "】";
    case ':':  return "：";
    case '<':  return "＜";
    case '>':  return "＞";
    case '@':  return "＠";
    case '%':  return "％";
    case '&':  return "＆";
    case '_':  return "＿";
    case '"':  return "”";
    case '~':  return "～";
    default:   return nullptr;
    }
}

} // namespace

void EzState::updatePreedit() {
    auto &inputPanel = ic_->inputPanel();
    if (mode_ == EzMode::CODING && !code_.empty()) {
        std::string hintText;
        for (char c : code_) {
            const char *r = radicalForCode(c);
            if (r) {
                hintText += r;
            }
        }
        Text preedit(hintText);
        preedit.setCursor(preedit.textLength());
        if (ic_->capabilityFlags().test(CapabilityFlag::Preedit)) {
            inputPanel.setClientPreedit(preedit);
        } else {
            inputPanel.setPreedit(preedit);
        }
        if (*engine_->config().livePreview) {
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

void EzState::clearNoMatchHint() {
    auto &inputPanel = ic_->inputPanel();
    if (!inputPanel.auxDown().empty()) {
        inputPanel.setAuxDown(Text());
        ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
    }
}

bool EzState::showCandidates() {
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
    inputPanel.setAuxDown(Text());
    inputPanel.setCandidateList(std::move(candidateList));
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
                }
                event.filterAndAccept();
                return;
            }
        }
    }

    // Space key
    if (event.key().check(FcitxKey_space) || event.key().check(FcitxKey_KP_Space)) {
        if (mode_ == EzMode::CODING) {
            if (showCandidates()) {
                mode_ = EzMode::SHOWING;
                updatePreedit();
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
