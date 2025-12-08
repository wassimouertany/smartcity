from PyQt5.QtCore import pyqtSignal, Qt, QTimer
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit,
    QLineEdit,
    QPushButton,
    QLabel,
    QFileDialog,
    QSizePolicy,
)


class ChatInput(QTextEdit):
    """
    Zone de saisie multi-ligne type messagerie.
    - Entrée simple : envoi du message.
    - Shift+Entrée : saut de ligne.
    """

    returnPressed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(False)
        self.setMaximumHeight(70)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not (
            event.modifiers() & Qt.ShiftModifier
        ):
            event.accept()
            self.returnPressed.emit()
            return
        super().keyPressEvent(event)


class ChatPanel(QWidget):
    """
    Panneau de chat moderne et clair.

    - send_text(str) est émis lorsque l'utilisateur envoie un message.
    - append_message(sender, text) est utilisé par le Node pour afficher les messages reçus.
    """

    send_text = pyqtSignal(str)
    mic_toggled = pyqtSignal(bool)
    cam_toggled = pyqtSignal(bool)

    def __init__(self):
        super().__init__()

        # identité locale / voisins (renseignés par MainWindow)
        self._local_id = "me"
        self._neighbors = []

        self._build_styles()
        self._build_layout()

    # ------------------------------------------------------------------
    # Métadonnées (id du nœud + voisins)
    # ------------------------------------------------------------------
    def set_metadata(self, local_id: str, neighbors: list) -> None:
        """
        Configure l'identité du nœud pour l'affichage.

        - local_id: ex. "127.0.0.1:9000"
        - neighbors: liste de chaînes "host:port"
        """
        self._local_id = local_id
        self._neighbors = neighbors or []
        if self._neighbors:
            chips = " ".join([f"<span style='background:#E5E7EB; color:#111827; padding:2px 8px; border-radius:12px; font-size:11px;'>● <span style='color:#10B981;'>online</span> · {n}</span>" for n in self._neighbors])
        else:
            chips = "<span style='color:#6B7280;'>aucun voisin configuré</span>"
        self.lbl_header.setText(f"<span style='background:#E0F2FE; color:#0C4A6E; padding:2px 8px; border-radius:12px; font-size:11px;'>Node: {local_id}</span>  {chips}")

    # ------------------------------------------------------------------
    # Construction UI
    # ------------------------------------------------------------------
    def _build_styles(self) -> None:
        self.setStyleSheet(
            """
            QLabel#Header { color: #334155; font-weight: 600; padding: 6px 8px; }
            QTextEdit#ChatView { background-color: #FFFFFF; color: #1F2937; padding: 14px; border: 1px solid #D1D5DB; border-radius: 12px; }
            QTextEdit#ChatInput { background-color: #F8FAFC; color: #1F2937; padding: 10px; border-radius: 12px; border: 1px solid #D1D5DB; }
            QPushButton { background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #2563EB, stop:1 #3B82F6); color: #FFFFFF; border-radius: 16px; padding: 8px 14px; }
            QPushButton:hover { background-color: #3B82F6; }
            QPushButton:pressed { background-color: #1D4ED8; }
            """
        )

    def _build_layout(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        # Bandeau d'information (id du nœud + voisins)
        self.lbl_header = QLabel("Chat entre nœuds")
        self.lbl_header.setObjectName("Header")
        layout.addWidget(self.lbl_header)

        # Zone d'affichage
        self.chat_view = QTextEdit()
        self.chat_view.setObjectName("ChatView")
        self.chat_view.setReadOnly(True)
        self.chat_view.setAcceptRichText(True)
        self.chat_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.chat_view)

        # Ligne commande en bas (texte + boutons)
        row = QHBoxLayout()
        row.setSpacing(6)

        self.chat_input = ChatInput()
        self.chat_input.setObjectName("ChatInput")
        self.chat_input.setPlaceholderText("Écrire un message...")
        self.chat_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.chat_input.returnPressed.connect(self._send)

        self.btn_send = QPushButton("Envoyer")
        self.btn_send.clicked.connect(self._send)

        self.btn_attach = QPushButton("📎")
        self.btn_attach.setToolTip("Joindre un fichier")
        self.btn_attach.clicked.connect(self._on_attach_file)

        self.btn_emoji = QPushButton("😊")
        self.btn_emoji.setToolTip("Insérer un emoji")
        self.btn_emoji.clicked.connect(self._on_insert_emoji)

        # Boutons audio/vidéo (état partagé entre nœuds)
        self.btn_mic = QPushButton("🎙")
        self.btn_mic.setToolTip("Basculer le micro")
        self.btn_mic.setCheckable(True)
        self.btn_mic.toggled.connect(self._on_mic_toggled)

        self.btn_cam = QPushButton("📷")
        self.btn_cam.setToolTip("Basculer la caméra")
        self.btn_cam.setCheckable(True)
        self.btn_cam.toggled.connect(self._on_cam_toggled)

        row.addWidget(self.btn_attach)
        row.addWidget(self.btn_emoji)
        row.addWidget(self.btn_mic)
        row.addWidget(self.btn_cam)
        row.addWidget(self.chat_input, stretch=1)
        row.addWidget(self.btn_send)

        layout.addLayout(row)

    # ------------------------------------------------------------------
    # Envoi de message
    # ------------------------------------------------------------------
    def _send(self) -> None:
        # ChatInput est un QTextEdit : on récupère son contenu brut
        text = self.chat_input.toPlainText().strip()
        if not text:
            return
        self.send_text.emit(text)
        self.chat_input.clear()

    # ------------------------------------------------------------------
    # Réception / affichage
    # ------------------------------------------------------------------
    def append_message(self, who: str, text: str) -> None:
        """
        Ajoute un message dans la vue de chat avec horodatage
        et style différent selon l'expéditeur.
        """
        from datetime import datetime

        ts = datetime.now().strftime("%H:%M")
        me = who in ("me", "You", "Moi", self._local_id)

        # style type WhatsApp/Messenger
        header_color = "#0EA5E9" if me else "#2563EB"
        bubble_bg = "#E8F0FE" if me else "#F1F5F9"
        align = "right" if me else "left"

        safe_text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        content_html = f"<span style=\"color:#0F172A; font-size:12px;\">{safe_text}</span>"
        try:
            import json
            obj = json.loads(text)
        except Exception:
            obj = None
        if isinstance(obj, dict) and obj.get("type") and obj.get("priority") and obj.get("location"):
            t = str(obj.get("type"))
            p = str(obj.get("priority")).lower()
            l = str(obj.get("location"))
            t_safe = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            l_safe = l.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            tl = t.lower()
            icon = "🚑" if tl == "ambulance" else ("⚠️" if tl == "accident" else ("🚦" if ("traf" in tl or tl == "traffic") else "ℹ️"))
            pr_bg = {"high": "#DC2626", "medium": "#D97706", "low": "#16A34A"}.get(p, "#6B7280")
            content_html = (
                f"<div style='display:inline-flex; align-items:center; gap:6px;'>"
                f"<span style='font-size:14px;'>{icon}</span>"
                f"<span style='color:#0F172A; font-weight:600; font-size:12px;'>{t_safe}</span>"
                f"<span style='background:{pr_bg}; color:white; padding:2px 8px; border-radius:12px; font-size:11px;'>{p}</span>"
                f"<span style='color:#374151; font-size:12px;'>· {l_safe}</span>"
                f"</div>"
            )

        status = "✓" if me else "●"
        status_color = "#64748B"

        initial = (who[:1] or "?").upper()
        avatar_bg = "#60A5FA" if not me else "#93C5FD"
        html = f"""
        <div style="margin:8px 0; text-align:{align};">
          <table style="display:inline-block;" cellspacing="0" cellpadding="0">
            <tr>
              <td style="vertical-align:top; {'' if not me else 'text-align:right;'}">
                <div style="width:28px; height:28px; border-radius:50%; background:{avatar_bg}; color:white; line-height:28px; text-align:center; font-size:12px; font-weight:bold;">{initial}</div>
              </td>
              <td style="vertical-align:top; padding-{ 'right' if me else 'left' }:6px;">
                <div style="color:{header_color}; font-weight:bold; font-size:11px;">{who}</div>
                <div style="display:inline-block; max-width:72%; padding:8px 12px; border-radius:16px; background-color:{bubble_bg}; border:1px solid #CBD5E1;">
                  {content_html}
                </div>
                <div style="font-size:10px; color:#6B7280; margin-top:2px;">{ts} · <span style="color:{status_color};">{status}{'✓' if me else ''}</span></div>
              </td>
            </tr>
          </table>
        </div>
        """
        self.chat_view.append(html)

        # Scroll automatique fluide vers le bas
        sb = self.chat_view.verticalScrollBar()
        sb.setValue(sb.maximum())

        # Petit flash de bordure pour nouveaux messages entrants des autres
        if not me:
            self._flash_new_message()

    # ------------------------------------------------------------------
    # Gestion audio / vidéo (statut)
    # ------------------------------------------------------------------
    def _on_mic_toggled(self, checked: bool) -> None:
        style_on = "background-color:#2E7D32; color:white; border-radius:8px;"
        style_off = "background-color:#424242; color:white; border-radius:8px;"
        self.btn_mic.setStyleSheet(style_on if checked else style_off)
        self.mic_toggled.emit(bool(checked))

    def _on_cam_toggled(self, checked: bool) -> None:
        style_on = "background-color:#00897B; color:white; border-radius:8px;"
        style_off = "background-color:#424242; color:white; border-radius:8px;"
        self.btn_cam.setStyleSheet(style_on if checked else style_off)
        self.cam_toggled.emit(bool(checked))

    def _flash_new_message(self) -> None:
        """Effet léger sur la zone de chat quand un nouveau message externe arrive."""
        original = self.chat_view.styleSheet()
        self.chat_view.setStyleSheet(
            original
            + "; border: 1px solid #60A5FA;"
        )
        QTimer.singleShot(
            250, lambda: self.chat_view.setStyleSheet(original)
        )

    def _on_attach_file(self) -> None:
        fname, _ = QFileDialog.getOpenFileName(self, "Sélectionner un fichier")
        if fname:
            import os
            name = os.path.basename(fname)
            self.send_text.emit(f"📎 {name}")
            self.append_message("me", f"Fichier joint: {name}")

    def _on_insert_emoji(self) -> None:
        emojis = ["😊", "🚦", "🚌", "💬", "📈", "⚠️"]
        self.chat_input.insertPlainText(emojis[0])
        self.btn_attach = QPushButton("📎")
        self.btn_attach.setToolTip("Joindre un fichier")
        self.btn_attach.clicked.connect(self._on_attach_file)

        self.btn_emoji = QPushButton("😊")
        self.btn_emoji.setToolTip("Insérer un emoji")
        self.btn_emoji.clicked.connect(self._on_insert_emoji)
