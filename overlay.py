"""Modern, sik, ustte duran seffaf arayuz (customtkinter).

Tkinter ana is parcaciginda calisir. Diger thread'ler post() ile guvenle gunceller.
Genel API (main.py kullanir): post(kind,value), run(), destroy(), toggle_visible(),
ve on_toggle_auto / on_answer_last / on_toggle_record / on_quit callback'leri.
"""
import queue

import customtkinter as ctk

import i18n

# --- Tokyo Night esintili palet ---
TRANSP = "#010203"   # pencere kose seffagligi icin anahtar renk
BG = "#16161e"       # ana govde
CARD = "#1f2335"     # ic kartlar
CARD2 = "#1a1e2e"    # metin kutusu arka plani
BORDER = "#2a2f45"
ACCENT = "#7aa2f7"   # mavi
CYAN = "#7dcfff"     # soru
GREEN = "#9ece6a"    # cevap / dinleme
RED = "#f7768e"      # kayit / kapat
AMBER = "#e0af68"    # yukleniyor
TEXT = "#c0caf5"
MUTE = "#565f89"

ctk.set_appearance_mode("dark")


class Overlay:
    def __init__(self, cfg):
        self.cfg = cfg
        self.q = queue.Queue()
        self.on_toggle_auto = lambda: None
        self.on_answer_last = lambda: None
        self.on_toggle_record = lambda: None
        self.on_quit = lambda: None
        self.on_lang_change = lambda lang: None
        self._visible = True
        self._recording = False
        self._pulse_on = False
        self._auto = True
        self._build()

    # ------------------------------------------------------------------ UI
    def _build(self):
        c = self.cfg
        w = c.get("width", 440)
        h = c.get("height", 560)
        fs = c.get("font_size", 13)

        root = ctk.CTk()
        self.root = root
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-alpha", c.get("opacity", 0.93))
        try:
            root.config(bg=TRANSP)
            root.wm_attributes("-transparentcolor", TRANSP)  # yuvarlak koseler (Windows)
        except Exception:
            pass
        sw = root.winfo_screenwidth()
        root.geometry(f"{w}x{h}+{sw - w - 24}+44")

        font = ctk.CTkFont(family="Segoe UI", size=fs)
        font_b = ctk.CTkFont(family="Segoe UI", size=fs, weight="bold")
        font_sm = ctk.CTkFont(family="Segoe UI", size=fs - 3)
        font_lbl = ctk.CTkFont(family="Segoe UI", size=fs - 4, weight="bold")
        font_q = ctk.CTkFont(family="Segoe UI", size=fs + 1)
        self._font_title = ctk.CTkFont(family="Segoe UI", size=fs, weight="bold")

        # tasiyici kart (yuvarlak kose -> dis kosesi seffaf gorunur)
        card = ctk.CTkFrame(root, corner_radius=18, fg_color=BG,
                            border_width=1, border_color=BORDER)
        card.pack(fill="both", expand=True)
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(5, weight=1)  # CEVAP kutusu buyusun

        # ---- baslik cubugu ----
        header = ctk.CTkFrame(card, fg_color="transparent", height=38)
        header.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        header.grid_columnconfigure(1, weight=1)
        self._dot = ctk.CTkLabel(header, text="●", width=14, text_color=GREEN,
                                 font=ctk.CTkFont(size=fs + 2))
        self._dot.grid(row=0, column=0, sticky="w")
        self._title = ctk.CTkLabel(header, text=i18n.t("title"), text_color=TEXT,
                                   font=self._font_title)
        self._title.grid(row=0, column=1, sticky="w")

        btns = ctk.CTkFrame(header, fg_color="transparent")
        btns.grid(row=0, column=2, sticky="e")
        # dil tusu (Dinle'nin solunda): gecilecek dili gosterir -> TR ikenken "EN"
        self.lang_btn = self._ghost(btns, i18n.other_lang().upper(), AMBER,
                                    lambda: self._toggle_lang(), font_sm, width=40)
        self.lang_btn.pack(side="left", padx=3)
        self.rec_btn = self._ghost(btns, i18n.t("btn_listen"), CYAN,
                                   lambda: self.on_toggle_record(), font_sm, width=58)
        self.rec_btn.pack(side="left", padx=3)
        self.auto_btn = self._ghost(btns, i18n.t("btn_auto_on"), GREEN,
                                    lambda: self.on_toggle_auto(), font_sm, width=64)
        self.auto_btn.pack(side="left", padx=3)
        self._ghost(btns, "–", MUTE, lambda: self.toggle_visible(), font_b,
                    width=30).pack(side="left", padx=3)
        self._ghost(btns, "✕", RED, lambda: self.on_quit(), font_b,
                    width=30, hover=RED).pack(side="left", padx=3)

        for wdg in (header, self._title, self._dot):
            wdg.bind("<Button-1>", self._start_move)
            wdg.bind("<B1-Motion>", self._on_move)

        # ---- durum satiri ----
        self.status = ctk.CTkLabel(card, text=i18n.t("status_starting"), text_color=MUTE,
                                   anchor="w", font=font_sm)
        self.status.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))

        # ---- SORU karti ----
        self._qhead = ctk.CTkLabel(card, text=i18n.t("lbl_question"), text_color=CYAN,
                                   anchor="w", font=font_lbl)
        self._qhead.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 2))
        self.question = ctk.CTkTextbox(card, fg_color=CARD, corner_radius=12,
                                       text_color=CYAN, font=font_q, wrap="word",
                                       height=74, border_width=0, activate_scrollbars=False)
        self.question.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 10))
        self.question.configure(state="disabled")

        # ---- CEVAP karti ----
        self._ahead = ctk.CTkLabel(card, text=i18n.t("lbl_answer"), text_color=GREEN,
                                   anchor="w", font=font_lbl)
        self._ahead.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 2))
        self.answer = ctk.CTkTextbox(card, fg_color=CARD, corner_radius=12,
                                     text_color=TEXT, font=font, wrap="word",
                                     border_width=0)
        self.answer.grid(row=5, column=0, sticky="nsew", padx=14, pady=(0, 6))
        self.answer.configure(state="disabled")

        # ---- ipucu ----
        self.hint = ctk.CTkLabel(card, text=i18n.t("hint"), text_color=MUTE,
                                 font=font_sm, wraplength=w - 40)
        self.hint.grid(row=6, column=0, sticky="ew", padx=18, pady=(0, 12))

        root.after(40, self._drain)
        root.after(600, self._pulse)

    def _ghost(self, parent, text, color, cmd, font, width=56, hover=None):
        """Hafif, hover'lı 'ghost' buton."""
        return ctk.CTkButton(
            parent, text=text, command=cmd, width=width, height=28, corner_radius=8,
            fg_color="transparent", hover_color=(hover or CARD), text_color=color,
            font=font, border_width=1, border_color=BORDER)

    # ------------------------------------------------------------ dil (TR/EN)
    def _toggle_lang(self):
        i18n.set_lang(i18n.other_lang())
        self._retranslate()
        self.on_lang_change(i18n.get_lang())  # main.py durum mesajini yeni dilde yeniler

    def _retranslate(self):
        """Tum statik metinleri guncel dile gore yeniden yazar (durum mesaji haric)."""
        self.lang_btn.configure(text=i18n.other_lang().upper())
        self._title.configure(text=i18n.t("title"))
        self._qhead.configure(text=i18n.t("lbl_question"))
        self._ahead.configure(text=i18n.t("lbl_answer"))
        self.hint.configure(text=i18n.t("hint"))
        # durum gosteren butonlar mevcut durumu koruyarak yeniden yazilir
        self._apply("auto", self._auto)
        self._apply("record", self._recording)

    # --------------------------------------------------------------- drag
    def _start_move(self, e):
        self._ox, self._oy = e.x, e.y

    def _on_move(self, e):
        x = self.root.winfo_x() + e.x - self._ox
        y = self.root.winfo_y() + e.y - self._oy
        self.root.geometry(f"+{x}+{y}")

    # ----------------------------------------------------- durum gostergesi
    def _pulse(self):
        # kayit sirasinda kirmizi nokta yanip soner
        if self._recording:
            self._pulse_on = not self._pulse_on
            self._dot.configure(text_color=RED if self._pulse_on else "#5a2a33")
        self.root.after(600, self._pulse)

    def _set_dot(self, color):
        self._dot.configure(text_color=color)

    # --------------------------------------------------- thread-guvenli API
    def post(self, kind, value=None):
        self.q.put((kind, value))

    def _drain(self):
        try:
            while True:
                kind, value = self.q.get_nowait()
                self._apply(kind, value)
        except queue.Empty:
            pass
        self.root.after(40, self._drain)

    def _box_set(self, box, text):
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("end", text)
        box.configure(state="disabled")

    def _box_append(self, box, text):
        box.configure(state="normal")
        box.insert("end", text)
        box.see("end")
        box.configure(state="disabled")

    def _apply(self, kind, value):
        if kind == "status":
            self.status.configure(text=value)
            low = str(value).lower()
            if not self._recording:
                if "hata" in low or "alinamadi" in low:
                    self._set_dot(RED)
                elif "yukleniyor" in low or "baslat" in low or "indiriliyor" in low:
                    self._set_dot(AMBER)
                elif "cevaplan" in low:
                    self._set_dot(ACCENT)
                else:
                    self._set_dot(GREEN)
        elif kind == "question":
            self._box_set(self.question, value)
        elif kind == "answer_clear":
            self._box_set(self.answer, "")
        elif kind == "answer_set":
            self._box_set(self.answer, value)
        elif kind == "answer_append":
            self._box_append(self.answer, value)
        elif kind == "auto":
            self._auto = bool(value)
            self.auto_btn.configure(
                text=i18n.t("btn_auto_on" if self._auto else "btn_auto_off"),
                text_color=GREEN if self._auto else MUTE,
                border_color=GREEN if self._auto else BORDER)
        elif kind == "record":
            self._recording = bool(value)
            if self._recording:
                self.rec_btn.configure(text=i18n.t("btn_recording"),
                                       text_color=RED, border_color=RED)
                self._set_dot(RED)
            else:
                self.rec_btn.configure(text=i18n.t("btn_listen"),
                                       text_color=CYAN, border_color=BORDER)
                self._set_dot(GREEN)

    # -------------------------------------------------------------- pencere
    def toggle_visible(self):
        if self._visible:
            self.root.withdraw()
        else:
            self.root.deiconify()
            self.root.attributes("-topmost", True)
        self._visible = not self._visible

    def run(self):
        self.root.mainloop()

    def destroy(self):
        try:
            self.root.destroy()
        except Exception:
            pass
