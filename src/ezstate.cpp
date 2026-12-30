#include "ezstate.h"
#include "ezengine.h"
#include <fcitx-utils/keysym.h>
#include <fcitx-utils/textformatflags.h>
#include <fcitx/candidatelist.h>
#include <fcitx/event.h>
#include <fcitx/inputpanel.h>
#include <memory>
#include <string>
#include <vector>

namespace fcitx {

namespace {

int numpadDigitFromSym(KeySym sym) {
    if (sym >= FcitxKey_KP_0 && sym <= FcitxKey_KP_9) {
        return static_cast<int>(sym - FcitxKey_KP_0);
    }
    return -1;
}

uint32_t digitCharFromSym(KeySym sym) {
    if (sym >= FcitxKey_0 && sym <= FcitxKey_9) {
        return static_cast<uint32_t>('0' + (sym - FcitxKey_0));
    }
    return 0;
}

uint32_t ctrlPunctCharFromSym(KeySym sym) {
    switch (sym) {
    case FcitxKey_comma:
        return ',';
    case FcitxKey_period:
        return '.';
    case FcitxKey_semicolon:
        return ';';
    case FcitxKey_apostrophe:
        return '\'';
    default:
        return 0;
    }
}

ez75::EzKeyEvent translateKeyEvent(const KeyEvent &event) {
    using Special = ez75::EzKeyEvent::SpecialKey;

    ez75::EzKeyEvent ev;
    const auto states = event.key().states();
    ev.shift = states.test(KeyState::Shift);
    ev.ctrl = states.test(KeyState::Ctrl);
    ev.alt = states.test(KeyState::Alt);
    ev.win = states.testAny(KeyStates{
        KeyState::Super, KeyState::Super2, KeyState::Hyper, KeyState::Meta});

    const KeySym sym = event.key().sym();
    const KeySym rawSym = event.rawKey().sym();

    switch (sym) {
    case FcitxKey_space:
    case FcitxKey_KP_Space:
        ev.special = Special::Space;
        return ev;
    case FcitxKey_Return:
    case FcitxKey_KP_Enter:
        ev.special = Special::Enter;
        return ev;
    case FcitxKey_BackSpace:
        ev.special = Special::BackSpace;
        return ev;
    case FcitxKey_Escape:
        ev.special = Special::Escape;
        return ev;
    case FcitxKey_Tab:
        ev.special = Special::Tab;
        return ev;
    case FcitxKey_ISO_Left_Tab:
        ev.special = Special::Tab;
        ev.shift = true;
        return ev;
    case FcitxKey_Left:
    case FcitxKey_KP_Left:
        ev.special = Special::Left;
        return ev;
    case FcitxKey_Right:
    case FcitxKey_KP_Right:
        ev.special = Special::Right;
        return ev;
    case FcitxKey_Up:
    case FcitxKey_KP_Up:
        ev.special = Special::Up;
        return ev;
    case FcitxKey_Down:
    case FcitxKey_KP_Down:
        ev.special = Special::Down;
        return ev;
    case FcitxKey_Page_Up:
    case FcitxKey_KP_Page_Up:
        ev.special = Special::PageUp;
        return ev;
    case FcitxKey_Page_Down:
    case FcitxKey_KP_Page_Down:
        ev.special = Special::PageDown;
        return ev;
    default:
        break;
    }

    int kpDigit = numpadDigitFromSym(rawSym);
    if (kpDigit < 0) {
        kpDigit = numpadDigitFromSym(sym);
    }
    if (kpDigit >= 0) {
        ev.numpadDigit = kpDigit;
        ev.unicode = static_cast<uint32_t>('0' + kpDigit);
        return ev;
    }

    if (ev.alt && !ev.ctrl && !ev.win) {
        uint32_t ch = digitCharFromSym(rawSym);
        if (ch == 0) {
            ch = digitCharFromSym(sym);
        }
        ev.unicode = ch;
        return ev;
    }

    if (ev.ctrl && !ev.alt && !ev.win) {
        uint32_t ch = ctrlPunctCharFromSym(rawSym);
        if (ch == 0) {
            ch = ctrlPunctCharFromSym(sym);
        }
        ev.unicode = ch;
        return ev;
    }

    ev.unicode = Key::keySymToUnicode(sym);
    return ev;
}

class EzCandidateWord final : public CandidateWord {
public:
    EzCandidateWord(EzEngine *engine, size_t indexInPage, Text text)
        : CandidateWord(std::move(text))
        , engine_(engine)
        , indexInPage_(indexInPage) {}

    void select(InputContext *inputContext) const override {
        if (!inputContext) {
            return;
        }
        if (auto *state = inputContext->propertyFor(&engine_->factory())) {
            state->selectCandidateAt(indexInPage_);
        }
    }

private:
    EzEngine *engine_;
    size_t indexInPage_;
};

class EzCandidateList final : public CandidateList,
                              public PageableCandidateList {
public:
    EzCandidateList(EzEngine *engine, InputContext *ic,
                    const ez75::EzUiSnapshot &ui)
        : engine_(engine)
        , ic_(ic)
        , cursorIndex_(static_cast<int>(ui.cursorInPage))
        , currentPage_(static_cast<int>(ui.currentPage))
        , totalPages_(static_cast<int>(ui.totalPages > 0 ? ui.totalPages : 1))
        , layoutHint_(ui.compactHorizontalStrip ? CandidateLayoutHint::Horizontal
                                                : CandidateLayoutHint::Vertical) {
        setPageable(this);

        static const char *kLabels[10] = {
            "1. ", "2. ", "3. ", "4. ", "5. ",
            "6. ", "7. ", "8. ", "9. ", "0. ",
        };

        const size_t count = ui.pageItems.size();
        labels_.reserve(count);
        candidates_.reserve(count);
        for (size_t i = 0; i < count; ++i) {
            labels_.emplace_back(i < 10 ? kLabels[i] : "");
            Text candText;
            candText.append(ui.pageItems[i].word);
            if (!ui.pageItems[i].suffixCode.empty()) {
                candText.append(" ");
                candText.append(ui.pageItems[i].suffixCode);
            }
            candidates_.push_back(
                std::make_unique<EzCandidateWord>(engine_, i, std::move(candText)));
        }
        if (cursorIndex_ < 0 ||
            cursorIndex_ >= static_cast<int>(candidates_.size())) {
            cursorIndex_ = candidates_.empty() ? -1 : 0;
        }
    }

    const Text &label(int idx) const override {
        static const Text kEmpty;
        if (idx < 0 || idx >= static_cast<int>(labels_.size())) {
            return kEmpty;
        }
        return labels_[static_cast<size_t>(idx)];
    }

    const CandidateWord &candidate(int idx) const override {
        return *candidates_.at(static_cast<size_t>(idx));
    }

    int size() const override { return static_cast<int>(candidates_.size()); }
    int cursorIndex() const override { return cursorIndex_; }
    CandidateLayoutHint layoutHint() const override { return layoutHint_; }

    bool hasPrev() const override { return currentPage_ > 0; }
    bool hasNext() const override { return currentPage_ + 1 < totalPages_; }
    bool usedNextBefore() const override { return totalPages_ > 1; }
    int totalPages() const override { return totalPages_; }
    int currentPage() const override { return currentPage_; }

    void prev() override {
        if (!ic_) {
            return;
        }
        if (auto *state = ic_->propertyFor(&engine_->factory())) {
            state->pageTurn(false);
        }
    }

    void next() override {
        if (!ic_) {
            return;
        }
        if (auto *state = ic_->propertyFor(&engine_->factory())) {
            state->pageTurn(true);
        }
    }

private:
    EzEngine *engine_;
    InputContext *ic_;
    std::vector<Text> labels_;
    std::vector<std::unique_ptr<EzCandidateWord>> candidates_;
    int cursorIndex_ = -1;
    int currentPage_ = 0;
    int totalPages_ = 1;
    CandidateLayoutHint layoutHint_ = CandidateLayoutHint::Vertical;
};

} // namespace

EzState::EzState(EzEngine *engine, InputContext *ic)
    : engine_(engine), ic_(ic) {
    core_.initShared(
        engine_->mainDict(), engine_->zhuyinDict(),
        [engine = engine_]() { engine->ensureZhuyinLoaded(); },
        engine_->languageModel(), engine_->learningStore(),
        [engine = engine_](ez75::EzLearningStore &) {
            return engine->flushLearningStore();
        });
    syncConfig();
}

void EzState::syncConfig() {
    const uint64_t ver = engine_->configVersion();
    if (syncedConfigVersion_ != ver) {
        core_.setConfig(engine_->buildCoreConfig());
        syncedConfigVersion_ = ver;
    }
}

void EzState::applyResult(const ez75::EzProcessResult &res) {
    if (!res.commitUtf8.empty()) {
        ic_->commitString(res.commitUtf8);
    }
    if (res.uiDirty) {
        renderUi(res.ui);
    }
}

void EzState::renderUi(const ez75::EzUiSnapshot &ui) {
    auto &inputPanel = ic_->inputPanel();
    inputPanel.reset();

    Text preedit;
    if (!ui.preeditSegments.empty()) {
        for (const auto &seg : ui.preeditSegments) {
            if (seg.textUtf8.empty()) {
                continue;
            }
            if (seg.kind == ez75::PreeditSegmentKind::Target) {
                preedit.append(seg.textUtf8,
                               TextFormatFlags{TextFormatFlag::HighLight,
                                               TextFormatFlag::Underline});
            } else {
                preedit.append(seg.textUtf8, TextFormatFlag::Underline);
            }
        }
        const size_t caret =
            (ui.preeditCaretUtf8Offset == std::string::npos)
                ? ui.preeditUtf8.size()
                : ui.preeditCaretUtf8Offset;
        preedit.setCursor(static_cast<int>(caret));
    } else if (!ui.preeditUtf8.empty()) {
        preedit.append(ui.preeditUtf8, TextFormatFlag::Underline);
        preedit.setCursor(static_cast<int>(preedit.textLength()));
    }

    if (!preedit.empty()) {
        if (ic_->capabilityFlags().test(CapabilityFlag::Preedit)) {
            inputPanel.setClientPreedit(preedit);
        } else {
            inputPanel.setPreedit(preedit);
        }
    }

    if (!ui.auxDownUtf8.empty()) {
        inputPanel.setAuxDown(Text(ui.auxDownUtf8));
    }

    if (!ui.pageItems.empty()) {
        inputPanel.setCandidateList(
            std::make_unique<EzCandidateList>(engine_, ic_, ui));
    }

    ic_->updatePreedit();
    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
}

void EzState::keyEvent(KeyEvent &event) {
    syncConfig();
    const auto ev = translateKeyEvent(event);
    const auto res = core_.handleKeyEvent(ev);
    applyResult(res);
    if (res.handled) {
        event.filterAndAccept();
    }
}

void EzState::selectCandidateAt(size_t indexInPage) {
    syncConfig();
    applyResult(core_.selectCandidateAt(indexInPage));
}

void EzState::pageTurn(bool next) {
    syncConfig();
    ez75::EzKeyEvent ev;
    ev.special = next ? ez75::EzKeyEvent::SpecialKey::PageDown
                      : ez75::EzKeyEvent::SpecialKey::PageUp;
    applyResult(core_.handleKeyEvent(ev));
}

void EzState::reset() {
    (void)core_.reset(true);
    ic_->inputPanel().reset();
    ic_->updatePreedit();
    ic_->updateUserInterface(UserInterfaceComponent::InputPanel);
}

void EzState::release() {
    reset();
}

} // namespace fcitx
