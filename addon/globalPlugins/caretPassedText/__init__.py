# -*- coding: UTF-8 -*-
# caretPassedText: anuncia o texto atravessado pelo cursor do sistema.
# Copyright (C) 2026 Bruno da Costa Pinheiro (Zaori), https://github.com/zaorion
# Este arquivo é distribuído sob a GNU General Public License versão 2 ou posterior.
# Consulte o arquivo COPYING.txt para mais detalhes.

"""Complemento global do NVDA.

Muda o anúncio das setas horizontais (caracteres) e de Ctrl+setas horizontais
(palavras) em campos editáveis: em vez de falar o texto que está na posição de
chegada do cursor, fala o trecho que o cursor atravessou.

Funcionamento resumido:

* Uma classe sobreposta (overlay class) é inserida apenas em objetos que já são
  ``editableText.EditableText``. Nenhum arquivo do NVDA é alterado e nenhum
  método do NVDA é substituído globalmente (sem monkey patch).
* Em modo de navegação de páginas, quem trata as setas é o "tree interceptor"
  do NVDA, que tem prioridade sobre o objeto; por isso o complemento só atua
  no modo de foco e em campos de edição comuns.
* Campos de senha (protegidos), seleção existente e qualquer erro fazem o
  complemento devolver o controle ao comportamento padrão do NVDA.
* Em terminais (console), o NVDA não consegue posicionar o cursor; por isso
  Ctrl+setas sempre usam o modo "só anúncio" ali.
* O cursor de revisão (teclado numérico) é tratado em ``reviewCursor.py``.
* Nenhum texto é gravado no log, transmitido ou armazenado.
"""

import time

import addonHandler
import api
import braille
import config
import controlTypes
import editableText
import globalVars
import gui
import speech
import textInfos
import tones
import ui
import wx
from gui import guiHelper
from gui.settingsDialogs import NVDASettingsDialog, SettingsPanel
from logHandler import log
from NVDAObjects.behaviors import Terminal
from scriptHandler import isScriptWaiting, script, willSayAllResume

from . import textLogic
from .reviewCursor import ReviewPassedTextPlugin

addonHandler.initTranslation()

CONFIG_SECTION = "caretPassedText"

WORD_MODE_ANNOUNCE = "announce"
WORD_MODE_MOVE = "move"
WORD_MODES = (WORD_MODE_MOVE, WORD_MODE_ANNOUNCE)

confspec = {
	"enabled": "boolean(default=True)",
	"characters": "boolean(default=True)",
	"words": "boolean(default=True)",
	"wordMode": f"option({', '.join(repr(m) for m in WORD_MODES)}, default={WORD_MODE_MOVE!r})",
	"reportBoundaries": "boolean(default=True)",
	"terminals": "boolean(default=True)",
	"announceDeleted": "boolean(default=True)",
	"reviewCursor": "boolean(default=True)",
}

#: Acima deste tamanho o trecho atravessado não é falado; usa-se o anúncio padrão.
#: Protege contra controles que informam saltos inesperados do cursor.
MAX_PASSED_TEXT_LENGTH = 500

#: Seleções apagadas com até este tamanho, numa linha só, são faladas por inteiro;
#: acima disso fala-se apenas "trecho apagado".
MAX_DELETED_SELECTION_SPOKEN = 50

#: Categoria dos comandos na caixa de diálogo "Definir comandos" do NVDA.
# Translators: Category of the add-on commands in the Input gestures dialog.
SCRIPT_CATEGORY = _("Caret Passed Text (aka Careta)")


def playToggleSound(enabled: bool):
	"""Feedback sonoro: um bipe agudo ao ativar e um bipe grave ao desativar."""
	try:
		tones.beep(880 if enabled else 440, 80)
	except Exception:
		log.debug("caretPassedText: falha ao tocar o som de ativação", exc_info=True)


def getConf(key):
	try:
		return config.conf[CONFIG_SECTION][key]
	except KeyError:
		return None


def _wordModeLabels():
	return {
		# Translators: Word mode in which NVDA only changes what is announced.
		WORD_MODE_ANNOUNCE: _("Announce passed text only (application moves the caret)"),
		# Translators: Word mode in which the add-on moves the caret like TalkBack.
		WORD_MODE_MOVE: _("Move to word start or end, like TalkBack"),
	}


class CaretPassedTextEditable(editableText.EditableText):
	"""Classe sobreposta inserida em objetos de texto editável.

	Só substitui os scripts ``caret_moveByCharacter`` e ``caret_moveByWord``.
	Para qualquer gesto ou situação não tratados, chama a implementação original
	(``super()``), que inclui eventuais personalizações de outras classes.
	"""

	# --- Verificações de contexto -------------------------------------------------

	def _caretPassedText_isTerminal(self) -> bool:
		return isinstance(self, Terminal)

	def _caretPassedText_isUsable(self) -> bool:
		"""Retorna False quando o complemento não deve atuar neste objeto agora."""
		if not getConf("enabled"):
			return False
		if self._caretPassedText_isTerminal() and not getConf("terminals"):
			return False
		try:
			if self.isProtected:
				return False
		except Exception:
			# Se não for possível saber se é senha, não arriscar.
			return False
		return True

	def _caretPassedText_hasSelection(self) -> bool:
		"""True se há texto selecionado ou se não foi possível verificar."""
		try:
			sel = self.makeTextInfo(textInfos.POSITION_SELECTION)
			return not sel.isCollapsed
		except Exception:
			# Consoles podem não informar seleção; ali as setas não editam seleção.
			return not self._caretPassedText_isTerminal()

	@staticmethod
	def _caretPassedText_direction(gesture, wantControl: bool) -> int:
		return textLogic.describeKeyDirection(
			getattr(gesture, "mainKeyName", None),
			getattr(gesture, "modifierNames", None),
			wantControl,
		)

	# --- Scripts substituídos ----------------------------------------------------

	def script_caret_moveByCharacter(self, gesture):
		# Este script também é ligado a Home e End pelo NVDA; esses seguem o padrão.
		direction = self._caretPassedText_direction(gesture, wantControl=False)
		if not direction or not getConf("characters") or not self._caretPassedText_isUsable():
			return super().script_caret_moveByCharacter(gesture)
		self._caretPassedText_nativeMove(gesture, textInfos.UNIT_CHARACTER, direction)

	def script_caret_moveByWord(self, gesture):
		direction = self._caretPassedText_direction(gesture, wantControl=True)
		if not direction or not getConf("words") or not self._caretPassedText_isUsable():
			return super().script_caret_moveByWord(gesture)
		# Num console o cursor não pode ser posicionado pelo NVDA: só anúncio.
		if getConf("wordMode") == WORD_MODE_MOVE and not self._caretPassedText_isTerminal():
			self._caretPassedText_talkBackWordMove(gesture, direction)
		else:
			self._caretPassedText_nativeMove(gesture, textInfos.UNIT_WORD, direction)

	def _caretPassedText_canAnnounceDeleted(self) -> bool:
		return bool(getConf("announceDeleted")) and self._caretPassedText_isUsable()

	def _caretPassedText_selection(self):
		"""Seleção atual não vazia, ou None (sem seleção ou impossível verificar)."""
		try:
			sel = self.makeTextInfo(textInfos.POSITION_SELECTION)
			return None if sel.isCollapsed else sel
		except Exception:
			return None

	def script_caret_backspaceCharacter(self, gesture):
		sel = self._caretPassedText_selection() if self._caretPassedText_canAnnounceDeleted() else None
		if sel is None:
			# Sem seleção, o NVDA já fala o caractere apagado.
			return super().script_caret_backspaceCharacter(gesture)
		self._caretPassedText_deleteSelection(gesture, sel)

	def script_caret_backspaceWord(self, gesture):
		sel = self._caretPassedText_selection() if self._caretPassedText_canAnnounceDeleted() else None
		if sel is None:
			return super().script_caret_backspaceWord(gesture)
		self._caretPassedText_deleteSelection(gesture, sel)

	def script_caret_deleteCharacter(self, gesture):
		if getattr(gesture, "modifierNames", None) or not self._caretPassedText_canAnnounceDeleted():
			return super().script_caret_deleteCharacter(gesture)
		sel = self._caretPassedText_selection()
		if sel is not None:
			self._caretPassedText_deleteSelection(gesture, sel)
		else:
			self._caretPassedText_delete(gesture, textInfos.UNIT_CHARACTER)

	def script_caret_deleteWord(self, gesture):
		if not self._caretPassedText_canAnnounceDeleted():
			return super().script_caret_deleteWord(gesture)
		sel = self._caretPassedText_selection()
		if sel is not None:
			self._caretPassedText_deleteSelection(gesture, sel)
		else:
			self._caretPassedText_delete(gesture, textInfos.UNIT_WORD)

	# Preserva o comportamento do NVDA de retomar a leitura contínua, se houver.
	script_caret_moveByCharacter.resumeSayAllMode = getattr(
		editableText.EditableText.script_caret_moveByCharacter, "resumeSayAllMode", None,
	)
	script_caret_moveByWord.resumeSayAllMode = getattr(
		editableText.EditableText.script_caret_moveByWord, "resumeSayAllMode", None,
	)

	# --- Movimento nativo (setas e modo de palavras "só anúncio") ----------------

	def _caretPassedText_nativeMove(self, gesture, unit, direction):
		"""Envia a tecla ao aplicativo e anuncia o trecho que o cursor atravessou.

		O aplicativo continua decidindo para onde o cursor vai; o complemento só
		muda o que é falado.
		"""
		# Antes de enviar a tecla, qualquer falha devolve ao comportamento padrão.
		try:
			if self._caretPassedText_hasSelection():
				raise _Fallback()
			oldInfo = self.makeTextInfo(textInfos.POSITION_CARET)
			oldInfo.collapse()
			bookmark = oldInfo.bookmark
		except Exception as e:
			if not isinstance(e, _Fallback):
				log.debug("caretPassedText: caret indisponível; usando comportamento padrão", exc_info=True)
			if unit == textInfos.UNIT_CHARACTER:
				return super().script_caret_moveByCharacter(gesture)
			return super().script_caret_moveByWord(gesture)

		# A partir daqui a tecla é enviada exatamente uma vez.
		gesture.send()
		try:
			caretMoved, newInfo = self._hasCaretMoved(bookmark)
		except Exception:
			log.debug("caretPassedText: falha ao detectar movimento", exc_info=True)
			self._caretScriptPostMovedHelper(unit, gesture, None)
			return
		self._caretPassedText_afterMove(gesture, unit, direction, oldInfo, caretMoved, newInfo)

	def _caretPassedText_afterMove(self, gesture, unit, direction, oldInfo, caretMoved, newInfo):
		if newInfo is None:
			# Outro script na fila ou mudança de foco: o NVDA também não fala nada.
			if not caretMoved and not isScriptWaiting():
				self._caretScriptPostMovedHelper(unit, gesture, None)
			return
		try:
			newInfo = newInfo.copy()
			newInfo.collapse()
			cmp = newInfo.compareEndPoints(oldInfo, "startToStart")
		except Exception:
			log.debug("caretPassedText: falha ao comparar posições", exc_info=True)
			self._caretScriptPostMovedHelper(unit, gesture, newInfo)
			return
		if cmp == 0:
			self._caretPassedText_notMoved(gesture, unit, direction, newInfo)
			return
		self._caretPassedText_announcePassed(gesture, unit, oldInfo, newInfo)

	def _caretPassedText_notMoved(self, gesture, unit, direction, info):
		"""O cursor não mudou de lugar: início ou fim do texto, ou aplicativo lento."""
		atBoundary = False
		try:
			probe = info.copy()
			atBoundary = probe.move(textInfos.UNIT_CHARACTER, direction) == 0
		except Exception:
			atBoundary = False
		if not atBoundary:
			# Não sabemos o motivo (ex.: o aplicativo demorou): anúncio padrão do NVDA.
			self._caretScriptPostMovedHelper(unit, gesture, info)
			return
		# Atualiza revisão e braille sem falar o caractere à frente.
		self._caretScriptPostMovedHelper(None, gesture, info)
		if not getConf("reportBoundaries") or isScriptWaiting() or willSayAllResume(gesture):
			return
		if direction > 0:
			# Translators: Reported when the caret cannot move forward (end of the text).
			speech.speakMessage(_("end"))
		else:
			# Translators: Reported when the caret cannot move back (start of the text).
			speech.speakMessage(_("start"))

	def _caretPassedText_announcePassed(self, gesture, unit, oldInfo, newInfo):
		"""Fala o trecho entre a posição antiga e a nova do cursor."""
		try:
			if newInfo.compareEndPoints(oldInfo, "startToStart") > 0:
				passed = oldInfo.copy()
				passed.setEndPoint(newInfo, "endToStart")
			else:
				passed = newInfo.copy()
				passed.setEndPoint(oldInfo, "endToStart")
			text = passed.text or ""
		except Exception:
			log.debug("caretPassedText: falha ao obter o trecho atravessado", exc_info=True)
			self._caretScriptPostMovedHelper(unit, gesture, newInfo)
			return
		if not text or len(text) > MAX_PASSED_TEXT_LENGTH:
			self._caretScriptPostMovedHelper(unit, gesture, newInfo)
			return
		# Limpa a palavra digitada, atualiza o cursor de revisão e o braille,
		# exatamente como o NVDA faz, mas sem falar a posição de chegada.
		self._caretScriptPostMovedHelper(None, gesture, newInfo)
		if isScriptWaiting() or willSayAllResume(gesture):
			return
		try:
			if textLogic.isLineBreakOnly(text):
				# Translators: Reported when the caret passes over a line break.
				speech.speakMessage(_("line break"))
			elif unit == textInfos.UNIT_WORD and textLogic.isWhitespaceOnly(text):
				speech.speakSpelling(" ")
			else:
				# Usa a função de fala do NVDA para manter soletração de caracteres,
				# descrições de caracteres, símbolos e mudanças de formatação.
				speech.speakTextInfo(passed, unit=unit, reason=controlTypes.OutputReason.CARET)
		except Exception:
			log.debug("caretPassedText: falha ao falar o trecho atravessado", exc_info=True)

	# --- Delete e Ctrl+Delete: falar o que foi apagado, como o Backspace -------

	def _caretPassedText_delete(self, gesture, unit):
		"""Fala o trecho apagado à frente do cursor, e não o que ficou no lugar.

		O NVDA já faz assim no Backspace; no Delete ele fala o caractere que chegou
		à posição do cursor, o que parece indicar que a letra errada foi apagada.
		"""
		try:
			if self._caretPassedText_hasSelection():
				raise _Fallback()
			caret = self.makeTextInfo(textInfos.POSITION_CARET)
			caret.collapse()
			bookmark = caret.bookmark
			probe = caret.copy()
			if probe.move(textInfos.UNIT_CHARACTER, 1) == 0:
				# Fim do texto: nada a apagar; o NVDA cuida do anúncio.
				raise _Fallback()
			chunk = caret.copy()
			if unit == textInfos.UNIT_WORD:
				chunk.expand(textInfos.UNIT_WORD)
				chunk.setEndPoint(caret, "startToStart")
			else:
				chunk.setEndPoint(probe, "endToStart")
			deleted = (chunk.text or "").replace("\r\n", "\n")
			wordInfo = caret.copy()
			wordInfo.expand(textInfos.UNIT_WORD)
			origWord = wordInfo.text
		except Exception as e:
			if not isinstance(e, _Fallback):
				log.debug("caretPassedText: Delete indisponível; usando comportamento padrão", exc_info=True)
			if unit == textInfos.UNIT_CHARACTER:
				return super().script_caret_deleteCharacter(gesture)
			return super().script_caret_deleteWord(gesture)
		if not deleted or len(deleted) > MAX_PASSED_TEXT_LENGTH:
			if unit == textInfos.UNIT_CHARACTER:
				return super().script_caret_deleteCharacter(gesture)
			return super().script_caret_deleteWord(gesture)

		# A partir daqui a tecla é enviada exatamente uma vez.
		gesture.send()
		try:
			changed, newInfo = self._hasCaretMoved(bookmark, origWord=origWord)
		except Exception:
			changed, newInfo = False, None
		if not changed:
			# Nada mudou (campo somente leitura, aplicativo lento): anúncio padrão.
			if newInfo is not None or not isScriptWaiting():
				self._caretScriptPostMovedHelper(unit, gesture, newInfo)
			return
		self._caretScriptPostMovedHelper(None, gesture, newInfo)
		try:
			braille.handler.handleCaretMove(self)
		except Exception:
			pass
		if isScriptWaiting():
			return
		try:
			if textLogic.isLineBreakOnly(deleted):
				speech.speakMessage(_("line break"))
			elif len(deleted) > 1:
				speech.speakMessage(deleted)
			else:
				speech.speakSpelling(deleted)
		except Exception:
			log.debug("caretPassedText: falha ao falar o trecho apagado", exc_info=True)

	def _caretPassedText_waitSelectionGone(self) -> bool:
		"""Espera o aplicativo apagar a seleção. False se não apagou a tempo."""
		timeout = config.conf["editableText"]["caretMoveTimeoutMs"] / 1000
		timeout *= getattr(self, "_caretMovementTimeoutMultiplier", 1)
		start = time.time()
		while True:
			if isScriptWaiting():
				return False
			api.processPendingEvents(processEventQueue=False)
			try:
				if self.makeTextInfo(textInfos.POSITION_SELECTION).isCollapsed:
					return True
			except Exception:
				pass
			if time.time() - start >= timeout:
				return False
			time.sleep(0.01)

	def _caretPassedText_deleteSelection(self, gesture, sel):
		"""Apaga a seleção e fala o texto apagado (ou "trecho apagado", se longo)."""
		try:
			text = (sel.text or "").replace("\r\n", "\n")
		except Exception:
			text = ""
		gesture.send()
		if not self._caretPassedText_waitSelectionGone():
			# Não dá para saber se apagou: melhor não falar nada enganoso.
			return
		try:
			newInfo = self.makeTextInfo(textInfos.POSITION_CARET)
		except Exception:
			newInfo = None
		self._caretScriptPostMovedHelper(None, gesture, newInfo)
		try:
			braille.handler.handleCaretMove(self)
		except Exception:
			pass
		if isScriptWaiting():
			return
		try:
			if (
				not text
				or len(text) > MAX_DELETED_SELECTION_SPOKEN
				or (any(ch in textLogic.LINE_BREAK_CHARS for ch in text) and not textLogic.isLineBreakOnly(text))
			):
				# Translators: Reported when a long or multi-line selection is deleted.
				speech.speakMessage(_("text deleted"))
				return
			if textLogic.isLineBreakOnly(text):
				speech.speakMessage(_("line break"))
			elif len(text) == 1:
				speech.speakSpelling(text)
			else:
				speech.speakMessage(text)
			# Translators: Spoken after the deleted text, as in "Bruno deleted".
			speech.speakMessage(_("deleted"))
		except Exception:
			log.debug("caretPassedText: falha ao falar a seleção apagada", exc_info=True)

	# --- Modo de palavras parecido com o TalkBack (padrão) ----------------------

	def _caretPassedText_talkBackWordMove(self, gesture, direction):
		"""Posiciona o cursor no fim (avançando) ou início (voltando) da palavra.

		A tecla Ctrl+seta NÃO é enviada ao aplicativo: o NVDA calcula o destino e
		pede ao controle para posicionar o cursor (``updateCaret``). Se o controle
		não aceitar, a tecla é enviada e vale o modo "só anúncio".
		"""
		try:
			if self._caretPassedText_hasSelection():
				raise _Fallback()
			oldInfo = self.makeTextInfo(textInfos.POSITION_CARET)
			oldInfo.collapse()
			bookmark = oldInfo.bookmark
			if direction > 0:
				target = textLogic.findWordEndForward(oldInfo)
			else:
				target = textLogic.findWordStartBackward(oldInfo)
		except Exception as e:
			if not isinstance(e, (_Fallback, textLogic.WalkLimitExceeded)):
				log.debug("caretPassedText: cálculo de palavra falhou; usando tecla nativa", exc_info=True)
			self._caretPassedText_nativeMove(gesture, textInfos.UNIT_WORD, direction)
			return

		try:
			sameSpot = target.compareEndPoints(oldInfo, "startToStart") == 0
		except Exception:
			sameSpot = False
		if sameSpot:
			# Nada a atravessar: início ou fim do texto.
			self._caretPassedText_notMoved(gesture, textInfos.UNIT_WORD, direction, oldInfo)
			return

		try:
			target.updateCaret()
		except Exception:
			log.debug("caretPassedText: o controle não aceitou posicionar o cursor", exc_info=True)
			self._caretPassedText_nativeMove(gesture, textInfos.UNIT_WORD, direction)
			return

		try:
			caretMoved, newInfo = self._hasCaretMoved(bookmark)
		except Exception:
			caretMoved, newInfo = False, None
		if not caretMoved and newInfo is None and isScriptWaiting():
			return
		if not caretMoved:
			# O controle ignorou o pedido. Como a tecla ainda não foi enviada,
			# é seguro enviá-la agora e usar o movimento nativo.
			try:
				current = self.makeTextInfo(textInfos.POSITION_CARET)
				current.collapse()
				stillThere = current.compareEndPoints(oldInfo, "startToStart") == 0
			except Exception:
				stillThere = False
			if stillThere:
				self._caretPassedText_nativeMove(gesture, textInfos.UNIT_WORD, direction)
				return
			newInfo = None
		if newInfo is None:
			try:
				newInfo = self.makeTextInfo(textInfos.POSITION_CARET)
			except Exception:
				return
		self._caretPassedText_afterMove(
			gesture, textInfos.UNIT_WORD, direction, oldInfo, True, newInfo,
		)


class _Fallback(Exception):
	"""Sinal interno: usar o comportamento padrão do NVDA."""


class CaretPassedTextSettingsPanel(SettingsPanel):
	# Translators: Title of the add-on settings panel.
	title = _("Caret Passed Text (aka Careta)")

	def makeSettings(self, settingsSizer):
		helper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
		conf = config.conf[CONFIG_SECTION]

		self.enabledCheckBox = helper.addItem(
			# Translators: Checkbox in the add-on settings panel.
			wx.CheckBox(self, label=_("&Enable announcement of text passed by the caret")),
		)
		self.enabledCheckBox.SetValue(conf["enabled"])

		self.charactersCheckBox = helper.addItem(
			# Translators: Checkbox in the add-on settings panel.
			wx.CheckBox(self, label=_("Apply to &characters (left and right arrows)")),
		)
		self.charactersCheckBox.SetValue(conf["characters"])

		self.wordsCheckBox = helper.addItem(
			# Translators: Checkbox in the add-on settings panel.
			wx.CheckBox(self, label=_("Apply to &words (control+left and right arrows)")),
		)
		self.wordsCheckBox.SetValue(conf["words"])

		labels = _wordModeLabels()
		self.wordModeChoice = helper.addLabeledControl(
			# Translators: Label of the word mode combo box in the add-on settings panel.
			_("Word &mode:"),
			wx.Choice,
			choices=[labels[m] for m in WORD_MODES],
		)
		try:
			self.wordModeChoice.SetSelection(WORD_MODES.index(conf["wordMode"]))
		except ValueError:
			self.wordModeChoice.SetSelection(0)

		self.boundariesCheckBox = helper.addItem(
			# Translators: Checkbox in the add-on settings panel.
			wx.CheckBox(self, label=_("Report &start and end when the caret cannot move")),
		)
		self.boundariesCheckBox.SetValue(conf["reportBoundaries"])

		self.terminalsCheckBox = helper.addItem(
			# Translators: Checkbox in the add-on settings panel.
			wx.CheckBox(self, label=_("Apply in &terminals (Command Prompt, PowerShell, Windows Terminal)")),
		)
		self.terminalsCheckBox.SetValue(conf["terminals"])

		self.announceDeletedCheckBox = helper.addItem(
			# Translators: Checkbox in the add-on settings panel.
			wx.CheckBox(self, label=_("Announce &deleted text (backspace and delete)")),
		)
		self.announceDeletedCheckBox.SetValue(conf["announceDeleted"])

		self.reviewCursorCheckBox = helper.addItem(
			# Translators: Checkbox in the add-on settings panel.
			wx.CheckBox(self, label=_("Apply to te&xt review (review cursor, numeric keypad)")),
		)
		self.reviewCursorCheckBox.SetValue(conf["reviewCursor"])

	def onSave(self):
		conf = config.conf[CONFIG_SECTION]
		conf["enabled"] = self.enabledCheckBox.GetValue()
		conf["characters"] = self.charactersCheckBox.GetValue()
		conf["words"] = self.wordsCheckBox.GetValue()
		index = self.wordModeChoice.GetSelection()
		conf["wordMode"] = WORD_MODES[index] if 0 <= index < len(WORD_MODES) else WORD_MODE_MOVE
		conf["reportBoundaries"] = self.boundariesCheckBox.GetValue()
		conf["terminals"] = self.terminalsCheckBox.GetValue()
		conf["announceDeleted"] = self.announceDeletedCheckBox.GetValue()
		conf["reviewCursor"] = self.reviewCursorCheckBox.GetValue()


class GlobalPlugin(ReviewPassedTextPlugin):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		config.conf.spec[CONFIG_SECTION] = confspec
		self._panelAdded = False
		if globalVars.appArgs.secure:
			# Telas seguras: não adicionar interface de configuração.
			return
		NVDASettingsDialog.categoryClasses.append(CaretPassedTextSettingsPanel)
		self._panelAdded = True

	def _isReviewEnabled(self) -> bool:
		return bool(getConf("enabled") and getConf("reviewCursor"))

	def terminate(self):
		if self._panelAdded:
			try:
				NVDASettingsDialog.categoryClasses.remove(CaretPassedTextSettingsPanel)
			except ValueError:
				pass
		super().terminate()

	def chooseNVDAObjectOverlayClasses(self, obj, clsList):
		# Só objetos que já são texto editável para o NVDA.
		if not any(issubclass(cls, editableText.EditableText) for cls in clsList):
			return
		if CaretPassedTextEditable in clsList:
			return
		clsList.insert(0, CaretPassedTextEditable)

	# --- Comandos (o de ligar/desligar tem atalho padrão NVDA+Shift+F12; os demais
	# podem ser definidos em Preferências > Definir comandos) ---

	@script(
		# Translators: Description of a command in the Input gestures dialog.
		description=_("Turns announcement of text passed by the caret on or off"),
		category=SCRIPT_CATEGORY,
		gesture="kb:NVDA+shift+f12",
	)
	def script_toggleEnabled(self, gesture):
		conf = config.conf[CONFIG_SECTION]
		conf["enabled"] = not conf["enabled"]
		playToggleSound(conf["enabled"])
		if conf["enabled"]:
			# Translators: Reported when the add-on is turned on.
			ui.message(_("Caret passed text on"))
		else:
			# Translators: Reported when the add-on is turned off.
			ui.message(_("Caret passed text off"))

	@script(
		# Translators: Description of a command in the Input gestures dialog.
		description=_("Turns passed text for characters on or off"),
		category=SCRIPT_CATEGORY,
	)
	def script_toggleCharacters(self, gesture):
		conf = config.conf[CONFIG_SECTION]
		conf["characters"] = not conf["characters"]
		if conf["characters"]:
			# Translators: Reported when passed text for characters is turned on.
			ui.message(_("Passed characters on"))
		else:
			# Translators: Reported when passed text for characters is turned off.
			ui.message(_("Passed characters off"))

	@script(
		# Translators: Description of a command in the Input gestures dialog.
		description=_("Turns passed text for words on or off"),
		category=SCRIPT_CATEGORY,
	)
	def script_toggleWords(self, gesture):
		conf = config.conf[CONFIG_SECTION]
		conf["words"] = not conf["words"]
		if conf["words"]:
			# Translators: Reported when passed text for words is turned on.
			ui.message(_("Passed words on"))
		else:
			# Translators: Reported when passed text for words is turned off.
			ui.message(_("Passed words off"))

	@script(
		# Translators: Description of a command in the Input gestures dialog.
		description=_("Switches the word mode between announce only and TalkBack-like movement"),
		category=SCRIPT_CATEGORY,
	)
	def script_cycleWordMode(self, gesture):
		conf = config.conf[CONFIG_SECTION]
		try:
			index = WORD_MODES.index(conf["wordMode"])
		except ValueError:
			index = -1
		conf["wordMode"] = WORD_MODES[(index + 1) % len(WORD_MODES)]
		ui.message(_wordModeLabels()[conf["wordMode"]])

	@script(
		# Translators: Description of a command in the Input gestures dialog.
		description=_("Opens the settings of the caret passed text add-on"),
		category=SCRIPT_CATEGORY,
	)
	def script_openSettings(self, gesture):
		if not self._panelAdded:
			return
		wx.CallAfter(gui.mainFrame.popupSettingsDialog, NVDASettingsDialog, CaretPassedTextSettingsPanel)
