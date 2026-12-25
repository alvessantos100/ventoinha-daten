"""Testes determinísticos. Nenhum teste abre a interface ACPI."""

import io
import tempfile
import unittest
from contextlib import nullcontext, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from src import controller as ec


class SimulatedBoard(ec.Board):
    def __init__(self):
        self.registers = {
            0x740: 9,
            0x741: 0,
            0x751: ec.STRONG,
            0x43E: 81,
            0x464: 0x1C,
            0x465: 0xF1,
        }
        self.commands = []
        self.ack = True

    def read(self, addr):
        return self.registers[addr]

    def transact(self, command):
        self.commands.append(command)
        if self.ack:
            self.registers[0x751] = {cmd: mode for mode, cmd in ec.WRITES.items()}[
                command
            ]
        return b"No object was returned from evaluation of \\_SB.INOU.ECRW\n"


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.board = SimulatedBoard()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(ec, "STATE", Path(tmp.name) / "perfil"))
        self.enterContext(
            patch.object(ec, "connect", return_value=nullcontext(self.board))
        )
        self.enterContext(patch.object(ec.time, "sleep"))
        self.enterContext(redirect_stdout(io.StringIO()))

    def test_status_has_no_side_effects(self):
        ec.main("status")
        self.assertEqual(self.board.sample(), (ec.STRONG, 81, 7409))
        self.assertFalse(ec.STATE.exists())
        self.assertEqual(self.board.commands, [])

    def test_repeated_command_writes_once(self):
        for mode in ("silencioso", "forte"):
            ec.main(mode)
            ec.main(mode)
            self.assertEqual(ec.chosen(), ec.TARGETS[mode])
        self.assertEqual(
            self.board.commands, [ec.WRITES[ec.QUIET], ec.WRITES[ec.STRONG]]
        )

    def test_first_start_preserves_current_mode(self):
        self.board.registers[0x751] = ec.QUIET
        ec.main("restaurar")
        self.assertEqual(ec.chosen(), ec.QUIET)
        self.assertFalse(self.board.commands)

    def test_keyboard_change_is_saved_before_sleep(self):
        ec.main("forte")
        self.board.registers[0x751] = ec.QUIET
        ec.main("memorizar")
        self.board.registers[0x751] = ec.STRONG
        ec.main("restaurar")
        self.assertEqual(self.board.profile(), ec.QUIET)

    def test_invalid_saved_value_cannot_be_applied(self):
        ec.STATE.write_text("desconhecido")
        with self.assertRaises(RuntimeError):
            ec.main("restaurar")
        self.assertFalse(self.board.commands)

    def test_invalid_measurements_or_conflicts_block_writes(self):
        for address, value in [
            (0x740, 10),
            (0x741, 1),
            (0x751, 0),
            (0x751, 0x40),
            (0x43E, 0),
            (0x43E, 111),
            (0x464, 255),
        ]:
            with (
                self.subTest(address=address, value=value),
                patch.dict(self.board.registers, {address: value}),
            ):
                with self.assertRaises(RuntimeError):
                    ec.main("silencioso")
                self.assertFalse(self.board.commands)

    def test_profile_changed_during_read(self):
        with patch.object(self.board, "profile", side_effect=[ec.STRONG, ec.QUIET]):
            with self.assertRaises(RuntimeError):
                ec.main("silencioso")
        self.assertFalse(self.board.commands)

    def test_firmware_must_confirm_the_new_mode(self):
        ec.main("forte")
        self.board.ack = False
        with self.assertRaises(RuntimeError):
            ec.main("silencioso")
        self.assertEqual(len(self.board.commands), 1)
        self.assertEqual(ec.chosen(), ec.STRONG)

    def test_unknown_action_is_blocked(self):
        with self.assertRaises(RuntimeError):
            ec.main("turbo")
        self.assertFalse(self.board.commands)


class ProtocolTests(unittest.TestCase):
    def test_apparent_success_without_valid_byte_is_rejected(self):
        board = ec.Board(-1)
        for output in (
            b"",
            b"[Integer] = 1\n",
            b"[Integer] = 1FF\n",
            b"[Integer] = 1\n[Integer] = 2\n",
        ):
            with patch.object(board, "transact", return_value=output) as call:
                with self.assertRaises(RuntimeError):
                    board.read(0x751)
                call.assert_called_once()

    def test_unknown_register_is_not_requested(self):
        board = ec.Board(-1)
        with patch.object(board, "transact") as call:
            with self.assertRaises(RuntimeError):
                board.read(0)
            call.assert_not_called()

    def test_incompatible_hardware_stops_before_open(self):
        with (
            patch.object(ec, "check_model", side_effect=RuntimeError),
            patch.object(ec.os, "open") as opening,
        ):
            with self.assertRaises(RuntimeError):
                with ec.connect():
                    self.fail("A conexão deveria ser recusada")
            opening.assert_not_called()
