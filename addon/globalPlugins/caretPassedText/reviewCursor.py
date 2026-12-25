# -*- coding: UTF-8 -*-
# caretPassedText: texto atravessado pelo cursor de revisão.
# Copyright (C) 2026 Bruno da Costa Pinheiro (Zaori), https://github.com/zaorion
# Este arquivo é distribuído sob a GNU General Public License versão 2 ou posterior.
# Consulte o arquivo COPYING.txt para mais detalhes.

"""Revisão de texto (teclado numérico) que fala o trecho atravessado.

O cursor de revisão passa a ser tratado como um ponto entre dois caracteres.
Avançar deixa o cursor depois do que foi falado; voltar deixa o cursor antes.
Assim, marcar o início com NVDA+F9, avançar e copiar com NVDA+F10 pega exatamente
o que foi ouvido. O NVDA, por padrão, inclui na cópia o caractere que está na
posição do cursor; ``script_review_copy`` compensa isso.

Nada do NVDA é substituído: com o recurso desligado, em campos de senha ou na
tela de bloqueio, ``getScript`` não devolve estes comandos e o NVDA usa os dele.
Qualquer erro antes de mover o cursor também chama o comando original.
"""

import builtins

import addonHandler
import api
import controlTypes
import globalCommands
import globalPluginHandler
import speech
import textInfos
import ui
from logHandler import log
from scriptHandler import getLastScriptRepeatCount, script
from winAPI.sessionTracking import isLockScreenModeActive

from . import reviewLogic, textLogic

addonHandler.initTranslation()

# Translators: Category of the add-on commands in the Input gestures dialog.
SCRIPT_CATEGORY = _("Caret Passed Text (aka Careta)")


def _nvdaMessage(text):
	"""Tradução do próprio NVDA para mensagens que ele já tem ("Top", "Left"...)."""
	return builtins._(text)


def _reviewScript(name, gestures):
	"""Decorador: copia a descrição e os metadados do comando original do NVDA."""
	original = getattr(globalCommands.GlobalCommands, f"script_{name}")
	return script(
		description=original.__doc__,
		category=SCRIPT_CATEGORY,
		gestures=gestures,
		resumeSayAllMode=getattr(original, "resumeSayAllMode", None),
	)


class ReviewPassedTextPlugin(globalPluginHandler.GlobalPlugin):
	"""Comandos de revisão. A classe ``GlobalPlugin`` do complemento herda desta."""

	def _isReviewEnabled(self) -> bool:
		"""Definido pelo complemento conforme as configurações."""
		raise NotImplementedError

	def _isReviewUsable(self) -> bool:
		try:
			if not self._isReviewEnabled() or isLockScreenModeActive():
				return False
			return not getattr(api.getReviewPosition().obj, "isProtected", False)
		except Exception:
			return False

	def getScript(self, gesture):
		func = super().getScript(gesture)
		if func and func.__name__.startswith("script_review_") and not self._isReviewUsable():
			# Deixa a tecla para o comando original do NVDA.
			return None
		return func

	def _reviewMove(self, gesture, name, find, unit, boundaryMessage):
		"""Move com ``find`` e fala o trecho atravessado.

		``find`` recebe a posição recolhida e devolve ``(destino, trecho)``;
		``trecho`` é None quando não há mais nada a atravessar.
		"""
		native = getattr(globalCommands.commands, f"script_{name}")
		if not self._isReviewUsable():
			return native(gesture)
		try:
			pos = api.getReviewPosition().copy()
			pos.collapse()
			target, passed = find(pos)
			text = passed.text if passed is not None else ""
		except textLogic.WalkLimitExceeded:
			return native(gesture)
		except Exception:
			log.debug("caretPassedText: revisão indisponível; usando comando padrão", exc_info=True)
			return native(gesture)
		if passed is None:
			ui.reviewMessage(_nvdaMessage(boundaryMessage))
			return
		if not api.setReviewPosition(target):
			return native(gesture)
		if unit == textInfos.UNIT_LINE and not (text or "").strip():
			speech.speakMessage(_nvdaMessage("blank"))
		elif unit != textInfos.UNIT_LINE and textLogic.isLineBreakOnly(text or ""):
			speech.speakMessage(_("line break"))
		elif unit == textInfos.UNIT_WORD and textLogic.isWhitespaceOnly(text or ""):
			speech.speakSpelling(" ")
		else:
			speech.speakTextInfo(passed, unit=unit, reason=controlTypes.OutputReason.CARET)

	@_reviewScript("review_previousLine", ("kb:numpad7", "kb(laptop):NVDA+upArrow"))
	def script_review_previousLine(self, gesture):
		self._reviewMove(gesture, "review_previousLine", reviewLogic.previousLine, textInfos.UNIT_LINE, "Top")

	@_reviewScript("review_nextLine", ("kb:numpad9", "kb(laptop):NVDA+downArrow"))
	def script_review_nextLine(self, gesture):
		self._reviewMove(gesture, "review_nextLine", reviewLogic.nextLine, textInfos.UNIT_LINE, "Bottom")

	@_reviewScript("review_previousWord", ("kb:numpad4", "kb(laptop):NVDA+control+leftArrow"))
	def script_review_previousWord(self, gesture):
		self._reviewMove(gesture, "review_previousWord", reviewLogic.previousWord, textInfos.UNIT_WORD, "Top")

	@_reviewScript("review_nextWord", ("kb:numpad6", "kb(laptop):NVDA+control+rightArrow"))
	def script_review_nextWord(self, gesture):
		self._reviewMove(gesture, "review_nextWord", reviewLogic.nextWord, textInfos.UNIT_WORD, "Bottom")

	@_reviewScript("review_previousCharacter", ("kb:numpad1", "kb(laptop):NVDA+leftArrow"))
	def script_review_previousCharacter(self, gesture):
		self._reviewMove(
			gesture, "review_previousCharacter", reviewLogic.previousCharacter, textInfos.UNIT_CHARACTER, "Left",
		)

	@_reviewScript("review_nextCharacter", ("kb:numpad3", "kb(laptop):NVDA+rightArrow"))
	def script_review_nextCharacter(self, gesture):
		self._reviewMove(
			gesture, "review_nextCharacter", reviewLogic.nextCharacter, textInfos.UNIT_CHARACTER, "Right",
		)

	@_reviewScript("review_endOfLine", ("kb:shift+numpad3", "kb(laptop):NVDA+end"))
	def script_review_endOfLine(self, gesture):
		# Fala o último caractere, como o NVDA, mas deixa o cursor depois dele.
		self._reviewMove(gesture, "review_endOfLine", reviewLogic.endOfLine, textInfos.UNIT_CHARACTER, "Right")

	@_reviewScript("review_bottom", ("kb:shift+numpad9", "kb(laptop):NVDA+control+end"))
	def script_review_bottom(self, gesture):
		globalCommands.commands.script_review_bottom(gesture)
		if not self._isReviewUsable():
			return
		try:
			# O NVDA para sobre o último caractere; aqui o cursor fica depois dele.
			pos = api.getReviewPosition().copy()
			pos.collapse()
			end, passed = reviewLogic.nextCharacter(pos)
			if passed is not None:
				api.setReviewPosition(end)
		except Exception:
			log.debug("caretPassedText: falha ao ir para o fim do texto", exc_info=True)

	@_reviewScript("review_copy", ("kb:NVDA+f10",))
	def script_review_copy(self, gesture):
		commands = globalCommands.commands
		restore = None
		# No segundo toque o NVDA copia o trecho já calculado no primeiro.
		if getLastScriptRepeatCount() == 0 and self._isReviewUsable():
			try:
				restore = self._excludeLastCharacter(commands)
			except Exception:
				log.debug("caretPassedText: cópia sem ajuste do último caractere", exc_info=True)
		try:
			commands.script_review_copy(gesture)
		finally:
			if restore:
				restore()

	@staticmethod
	def _excludeLastCharacter(commands):
		"""Recua um caractere a ponta final do trecho, enquanto o NVDA o calcula.

		O NVDA soma um caractere à ponta final; recuar antes deixa a cópia exata.
		Devolve a função que desfaz o ajuste, ou None se não houve ajuste.
		"""
		review = api.getReviewPosition().copy()
		if hasattr(commands, "_getReviewCopyStartMarker"):
			holder, attr = commands, "_reviewCopyStartMarker"
			marker = commands._getReviewCopyStartMarker(review)
		else:
			# Versões anteriores do NVDA guardam a marca no próprio objeto.
			holder, attr = review.obj, "_copyStartMarker"
			marker = getattr(holder, attr, None)
		if not marker:
			return None
		pos = review.copy()
		pos.collapse()
		start = marker.copy()
		start.collapse()
		order = pos.compareEndPoints(start, "startToStart")
		if order == 0:
			# Nada atravessado: o NVDA copia o caractere na posição do cursor.
			return None
		last = pos if order > 0 else start
		if not last.move(textInfos.UNIT_CHARACTER, -1):
			return None
		if order > 0:
			if not api.setReviewPosition(last, clearNavigatorObject=False):
				return None
			return lambda: api.setReviewPosition(review, clearNavigatorObject=False)

		setattr(holder, attr, last)

		def restoreMarker():
			if getattr(holder, attr, None) is last:
				setattr(holder, attr, marker)

		return restoreMarker
