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

EzState::EzState(EzEngine *engine, InputContext *ic)
    : engine_(engine), ic_(ic) {}

void EzState::reset() {
    mode_ = EzMode::IDLE;
    code_.clear();
    ic_->inputPanel().reset();
    ic_->updatePreedit();
    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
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
    } else {
        inputPanel.setPreedit(Text());
        inputPanel.setClientPreedit(Text());
    }
    ic_->updatePreedit();
}

void EzState::showCandidates() {
    auto *dict = engine_->dictionary();
    if (!dict || code_.empty()) {
        return;
    }

    struct Match {
        std::string code;
        std::string word;
        uint32_t index;
        libime::PhraseFlag flag;
    };
    std::vector<Match> matches;
    dict->matchWords(code_, libime::TableMatchMode::Exact,
        [&matches](std::string_view code, std::string_view word,
                   uint32_t index, libime::PhraseFlag flag) {
            matches.push_back({std::string(code), std::string(word), index, flag});
            return true;
        });

    if (matches.empty()) {
        return;
    }

    std::stable_sort(matches.begin(), matches.end(),
        [](const Match &a, const Match &b) {
            auto priority = [](libime::PhraseFlag f) {
                switch (f) {
                case libime::PhraseFlag::User: return 0;
                case libime::PhraseFlag::Auto: return 1;
                default: return 2;
                }
            };
            int pa = priority(a.flag);
            int pb = priority(b.flag);
            if (pa != pb) return pa < pb;
            return a.index < b.index;
        });

    auto candidateList = std::make_unique<CommonCandidateList>();
    for (const auto &m : matches) {
        Text text;
        text.append(m.word);
        if (m.code != code_) {
            text.append(" ");
            text.append(m.code);
        }
        candidateList->append<EzCandidateWord>(text, m.word);
    }

    candidateList->setSelectionKey(selectionKeys);
    candidateList->setPageSize(10);
    candidateList->setGlobalCursorIndex(0);

    auto &inputPanel = ic_->inputPanel();
    inputPanel.setCandidateList(std::move(candidateList));
    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
}

void EzState::selectCandidate(int idx) {
    auto &inputPanel = ic_->inputPanel();
    auto cl = inputPanel.candidateList();
    if (!cl || idx < 0 || idx >= cl->size()) {
        return;
    }

    auto &candidate = cl->candidate(idx);
    engine_->learnWord(code_,
        static_cast<const EzCandidateWord *>(&candidate)->commitWord());
    candidate.select(ic_);
    reset();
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

        if (mode_ == EzMode::IDLE || mode_ == EzMode::CODING) {
            code_ += str;
            mode_ = EzMode::CODING;
            updatePreedit();
            event.filterAndAccept();
            return;
        }

        if (mode_ == EzMode::SHOWING) {
            // Numbers in SHOWING mode select candidates
            int idx = digitFromSym(event.key().sym());
            if (idx >= 0 && !event.key().hasModifier()) {
                selectCandidate(idx);
                event.filterAndAccept();
                return;
            }
            // Other valid chars: commit buffer and start new code
            commitBuffer();
            code_ = str;
            mode_ = EzMode::CODING;
            updatePreedit();
            event.filterAndAccept();
            return;
        }
    }

    // Space key
    if (event.key().check(FcitxKey_space) || event.key().check(FcitxKey_KP_Space)) {
        if (mode_ == EzMode::CODING) {
            showCandidates();
            if (ic_->inputPanel().candidateList()) {
                mode_ = EzMode::SHOWING;
            }
            updatePreedit();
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
            auto len = utf8::lengthValidated(code_);
            if (len > 0 && len != utf8::INVALID_LENGTH) {
                auto byteLen = utf8::ncharByteLength(code_.begin(), len - 1);
                code_.erase(byteLen);
            }
            if (code_.empty()) {
                mode_ = EzMode::IDLE;
            }
            updatePreedit();
            event.filterAndAccept();
            return;
        }
        if (mode_ == EzMode::SHOWING) {
            mode_ = EzMode::CODING;
            ic_->inputPanel().setCandidateList(nullptr);
            ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
            updatePreedit();
            event.filterAndAccept();
            return;
        }
    }

    // Return: commit raw buffer in CODING, select first candidate in SHOWING
    if (event.key().check(FcitxKey_Return) || event.key().check(FcitxKey_KP_Enter)) {
        if (mode_ == EzMode::CODING) {
            commitBuffer();
            event.filterAndAccept();
            return;
        }
        if (mode_ == EzMode::SHOWING) {
            auto cl = ic_->inputPanel().candidateList();
            if (cl && cl->size() > 0) {
                auto &candidate = cl->candidate(0);
                engine_->learnWord(code_,
                    static_cast<const EzCandidateWord *>(&candidate)->commitWord());
                candidate.select(ic_);
                reset();
            }
            event.filterAndAccept();
            return;
        }
    }
}

} // namespace fcitx
