import ast
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock


class SeedPacketNumberTests(unittest.TestCase):
    def test_numbers_use_the_active_layouts_offset_and_conveyor_clip(self):
        overlay = Path(__file__).resolve().parents[1] / 'pgvztool' / 'overlay.py'
        tree = ast.parse(overlay.read_text(encoding='utf-8'))
        draw_function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                             and node.name == 'DrawSeedPacketNumbers')
        mobile_clip = (0, 8, 83, 465)
        desktop_clip = (90, 0, 507, 600)
        original_clip = (-100, -100, 1200, 800)
        draws = []

        def draw_string(graphics, text, x, y, font, color, justification):
            draws.append((text, x, y, graphics.mClipRect))

        namespace = {
            'Lawn': NS(SeedBank=object, GameScenes=NS(Playing='playing')),
            'Sexy': NS(Graphics=object, Constants=NS(ConveyorBeltClipRect=mobile_clip),
                       AtlasResources=NS(IMAGE_CLASSIC_CONVEYORBELT=NS(GetCelWidth=lambda: 508)),
                       Resources=NS(FONT_DWARVENTODCRAFT12=object()), SexyColor=lambda *args: args,
                       TodLib=NS(DrawStringJustification=NS(LeftVerticalMiddle='left'),
                                 TodCommon=NS(TodDrawString=draw_string))),
            'SeedTypeNone': None,
        }
        exec(compile(ast.Module(body=[draw_function], type_ignores=[]), str(overlay), 'exec'), namespace)
        draw_numbers = namespace[draw_function.name]
        cases = (
            (True, True, 43, 0, desktop_clip, 600),
            (False, True, 3, 25, mobile_clip, 500),
            (True, False, 3, 0, original_clip, 600),
            (False, False, 3, 0, original_clip, 500),
        )
        for classic, conveyor, x, y, clip, board_height in cases:
            with self.subTest(classic=classic, conveyor=conveyor):
                draws.clear()
                namespace['Sexy'].Constants.BOARD_HEIGHT = board_height
                app = NS(mPlayerInfo=NS(mClassicSeedChooser=classic), mGameScene='playing',
                         IsSlotMachineLevel=lambda: False)
                board = NS(mApp=app, mCutScene=None, HasConveyorBeltSeedBank=lambda: conveyor)
                packet = NS(mPacketType='peashooter', mIndex=0, mClassicOffsetX=40 if conveyor else 0,
                            mOffsetY=25 if conveyor else 0, BeginDraw=Mock(return_value=True), EndDraw=Mock())
                bank = NS(mBoard=board, mNumPackets=2, mSeedPackets=[packet, NS(mPacketType=None)])
                graphics = NS(mClipRect=original_clip)

                def set_clip(*rect):
                    graphics.mClipRect = rect[0] if len(rect) == 1 else rect

                graphics.GetClipRect = lambda: graphics.mClipRect
                graphics.ClipRect = graphics.SetClipRect = set_clip
                graphics.ClearClipRect = lambda: set_clip(original_clip)

                draw_numbers(bank, graphics)

                self.assertEqual(draws, [('1', x + 1, y + 1, clip), ('1', x, y, clip)])
                self.assertEqual(graphics.mClipRect, original_clip)
                packet.EndDraw.assert_called_once_with(graphics)
