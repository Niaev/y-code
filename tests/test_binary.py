import unittest

from utils.handle_binary import (
    bytes_to_glyphs, format_bits, glyphs_to_bytes, pack_file, parse_bits, unpack_file,
)


class BinaryTests(unittest.TestCase):
    def test_paper_vectors(self) -> None:
        for values, hex_data in (
            ([], ''), ([0, 0], '00'), ([127, 64], 'ff'), ([82, 64, 0], 'a500'),
            ([0, 64, 64, 48, 32, 20, 12, 7], '01020304050607'), ([40, 64], '51'),
        ):
            with self.subTest(values=values, hex_data=hex_data):
                data = bytes.fromhex(hex_data)
                self.assertEqual(bytes_to_glyphs(data), bytes(values))
                self.assertEqual(glyphs_to_bytes(values), data)
        for bad in ([0], [127, 65], [0] * 9, [128, 0]):
            with self.assertRaises(ValueError):
                glyphs_to_bytes(bad)

    def test_file_vectors(self) -> None:
        for mode, data, hex_frame in (
            ('text', [], '59430200 0000000000000000'),
            ('glyphs', [], '59430201 0000000000000000'),
            ('binary', [], '59430202 0000000000000000'),
            ('text', [8, 9, 10], '59430200 0000000000000003 102450'),
            ('glyphs', [0, 0], '59430201 0000000000000002 0000'),
            ('glyphs', [40, 104], '59430201 0000000000000002 51a0'),
            ('binary', [82, 64, 0], '59430202 0000000000000003 a50000'),
            ('binary', [48, 88, 76, 48], '59430202 0000000000000004 61626300'),
            ('text', [40, 64], '59430200 0000000000000002 5100'),
            ('glyphs', [40, 64], '59430201 0000000000000002 5100'),
            ('binary', [40, 64], '59430202 0000000000000002 5100'),
        ):
            with self.subTest(mode=mode, data=data):
                frame = bytes.fromhex(hex_frame)
                self.assertEqual(pack_file(bytes(data), mode), frame)
                self.assertEqual(unpack_file(frame), (mode, bytes(data)))

    def test_bad_frames(self) -> None:
        frame = bytes.fromhex('59430200 0000000000000003 102450')
        for bad in (
            frame[:11], b'XX' + frame[2:], b'YC\x01' + frame[3:], b'YC\x02\x03' + frame[4:],
            frame[:-1], frame + b'\0', frame[:-1] + b'Q', frame[:4] + b'\xff' * 8,
            bytes.fromhex('59430201 0000000000000007 00000000000001'),
            bytes.fromhex('59430202 0000000000000000 ff'),
            bytes.fromhex('59430202 0000000000000001 00'),
            bytes.fromhex('59430202 0000000000000002 5104'),  # Bad final glyph.
            bytes.fromhex('59430202 0000000000000002 5101'),  # Bad final byte.
        ):
            with self.subTest(frame=bad), self.assertRaises(ValueError):
                unpack_file(bad)
        with self.assertRaises(ValueError):
            pack_file(b'\x80', 'text')
        with self.assertRaises(ValueError):
            pack_file(b'', 'unknown')

        for bad in ([0], [40, 65]):
            with self.assertRaises(ValueError):
                pack_file(bad, 'binary')

    def test_each_payload_padding_bit_is_rejected(self) -> None:
        # One to seven zero glyphs leave the same number of padding bits.
        for count in range(1, 8):
            header = bytes.fromhex(f'59430201 00000000000000{count:02x}')
            for bit in range(count):
                frame = header + bytes(count - 1) + bytes([1 << bit])
                with self.subTest(count=count, bit=bit), \
                        self.assertRaisesRegex(ValueError, 'Nonzero padding bits'):
                    unpack_file(frame)

    def test_each_binary_glyph_padding_bit_is_rejected(self) -> None:
        # For the byte 0x51, six bits finish the final glyph and two finish the payload.
        header = bytes.fromhex('59430202 0000000000000002 51')
        for bit in range(6):
            final_glyph = 64 | (1 << bit)
            frame = header + bytes([1 << (bit + 2)])
            with self.subTest(bit=bit):
                for read, data in ((glyphs_to_bytes, [40, final_glyph]), (unpack_file, frame)):
                    with self.subTest(reader=read.__name__), \
                            self.assertRaisesRegex(ValueError, 'padding in the final binary glyph'):
                        read(data)

    def test_all_values_and_tail_lengths(self) -> None:
        for size in range(257):
            data = bytes(range(size)) + bytes(size)
            self.assertEqual(glyphs_to_bytes(bytes_to_glyphs(data)), data)
            binary = bytes_to_glyphs(data)
            frame = pack_file(binary, 'binary')
            self.assertEqual(frame[4:], pack_file(binary, 'glyphs')[4:])
            self.assertEqual(unpack_file(frame), ('binary', binary))
            self.assertEqual(int.from_bytes(frame[4:12], 'big'), len(binary))
            self.assertEqual(frame[12:], data + bytes(int(len(data) % 7 != 0)))
            values = bytes(i % 128 for i in range(size)) + bytes(8 if size else 0)
            for mode in ('text', 'glyphs'):
                frame = pack_file(values, mode)
                self.assertEqual(len(frame), 12 + (len(values) * 7 + 7) // 8)
                self.assertEqual(unpack_file(frame), (mode, values))

    def test_bit_groups(self) -> None:
        self.assertEqual(format_bits([0, 8, 69, 127]), '0000000 0001000 1000101 1111111')
        self.assertEqual(parse_bits('0000000000100010001011111111'), bytes([0, 8, 69, 127]))
        values = bytes(range(128))
        written = format_bits(values)
        self.assertEqual(parse_bits(written), values)
        self.assertEqual(parse_bits(written.replace(' ', '')), values)
        self.assertEqual(parse_bits('111\n110 0'), bytes([7, 6, 0]))
        for invalid in ('1010201', '11111111', '11_0', '0b1', '-1', '11111111 0'):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                parse_bits(invalid)
