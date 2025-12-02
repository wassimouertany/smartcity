from PyQt5.QtCore import pyqtSignal, Qt, QTimer
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit,
    QLineEdit,
    QPushButton,
    QLabel,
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
            chips = " ".join([f"<span style='background:#1E3A8A; color:#FFFFFF; padding:2px 8px; border-radius:12px; font-size:11px;'>{n}</span>" for n in self._neighbors])
        else:
            chips = "<span style='color:#64748B;'>aucun voisin configuré</span>"
        self.lbl_header.setText(f"<span style='background:#14532D; color:#E3FBE9; padding:2px 8px; border-radius:12px; font-size:11px;'>Node: {local_id}</span>  {chips}")

    # ------------------------------------------------------------------
    # Construction UI
    # ------------------------------------------------------------------
    def _build_styles(self) -> None:
        self.setStyleSheet(
            """
            QTextEdit#ChatView {
                background-color: #0C1424;
                color: #E5E7EB;
                padding: 14px;
                border: 1px solid #1E293B;
                border-radius: 14px;
            }
            QTextEdit#ChatInput {
                background-color: #0F172A;
                color: #E5E7EB;
                padding: 10px;
                border-radius: 16px;
                border: 1px solid #1F2937;
            }
            QPushButton {
                background-color: #2563EB;
                color: #FFFFFF;
                border-radius: 18px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #3B82F6;
            }
            QPushButton:pressed {
                background-color: #1D4ED8;
            }
            """
        )

    def _build_layout(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        # Bandeau d'information (id du nœud + voisins)
        self.lbl_header = QLabel("Chat entre nœuds")
        self.lbl_header.setStyleSheet(
            "color:#9CA3AF; font-weight:bold; padding:4px 6px;"
        )
        layout.addWidget(self.lbl_header)

        # Zone d'affichage
        self.chat_view = QTextEdit()
        self.chat_view.setObjectName("ChatView")
        self.chat_view.setReadOnly(True)
        self.chat_view.setAcceptRichText(True)
        layout.addWidget(self.chat_view)

        # Ligne commande en bas (texte + boutons)
        row = QHBoxLayout()
        row.setSpacing(4)

        self.chat_input = ChatInput()
        self.chat_input.setObjectName("ChatInput")
        self.chat_input.setPlaceholderText("Écrire un message...")
        self.chat_input.returnPressed.connect(self._send)

        self.btn_send = QPushButton("Envoyer")
        self.btn_send.clicked.connect(self._send)

        # Boutons audio/vidéo (état partagé entre nœuds)
        self.btn_mic = QPushButton("🎙")
        self.btn_mic.setToolTip("Basculer le micro")
        self.btn_mic.setCheckable(True)
        self.btn_mic.toggled.connect(self._on_mic_toggled)

        self.btn_cam = QPushButton("📷")
        self.btn_cam.setToolTip("Basculer la caméra")
        self.btn_cam.setCheckable(True)
        self.btn_cam.toggled.connect(self._on_cam_toggled)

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
        header_color = "#22C55E" if me else "#60A5FA"
        bubble_bg = "#16A34A" if me else "#1F2937"
        align = "right" if me else "left"

        safe_text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        status = "✓" if me else "●"
        status_color = "#A5B4FC" if me else "#6B7280"

        initial = (who[:1] or "?").upper()
        avatar_bg = "#0EA5E9" if not me else "#22C55E"
        html = f"""
        <div style="margin:8px 0; text-align:{align};">
          <table style="display:inline-block;" cellspacing="0" cellpadding="0">
            <tr>
              <td style="vertical-align:top; {'' if not me else 'text-align:right;'}">
                <div style="width:28px; height:28px; border-radius:50%; background:{avatar_bg}; color:white; line-height:28px; text-align:center; font-size:12px; font-weight:bold;">{initial}</div>
              </td>
              <td style="vertical-align:top; padding-{ 'right' if me else 'left' }:6px;">
                <div style="color:{header_color}; font-weight:bold; font-size:11px;">{who}</div>
                <div style="display:inline-block; max-width:72%; padding:8px 12px; border-radius:16px; background-color:{bubble_bg}; border:1px solid rgba(255,255,255,0.08);">
                  <span style="color:#F9FAFB; font-size:12px;">{safe_text}</span>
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
            + "; border: 1px solid #FFCA28;"
        )
        QTimer.singleShot(
            250, lambda: self.chat_view.setStyleSheet(original)
        )
