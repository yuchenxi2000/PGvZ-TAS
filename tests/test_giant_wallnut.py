"""巨型坚果的滚动高度和同帧选靶基准。"""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace as NS


class GiantWallnutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / 'pgvztool' / 'hook.py'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_bowling_row_y')
        constants = NS(GRIDSIZEX=9, New=NS(Board_GridCellSizeX=80))
        env = {'Lawn': NS(Plant=object, SeedType=NS(GiantWallnut='giant')), 'Sexy': NS(Constants=constants)}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), 'exec'), env)
        cls.row_y = staticmethod(env[fn.name])

    def setUp(self):
        self.heights = [100, 80, 60, 40, 20, 0, 0, 0, 0]
        board = NS(PixelToGridXKeepOnBoard=lambda x, y: max(0, min(8, (x - 40) // 80)),
                   GridToPixelX=lambda col, row: 40 + 80 * col,
                   GridToPixelY=lambda col, row: 80 * row + self.heights[col])
        self.plant = NS(mBoard=board, mSeedType='giant', mRow=3, mPlantCol=1,
                        mX=120, mY=320, IsInPlay=lambda: True)

    def check_path(self, samples):
        for x, height in samples:
            with self.subTest(x=x):
                self.plant.mX = x
                target_y = self.row_y(240 + self.heights[0], self.plant)
                self.assertEqual(self.plant.mY, 240 + height)
                self.assertEqual(target_y, self.plant.mY)
                self.assertEqual(self.plant.mPlantCol, 1)

    def test_roof_and_flat_section(self):
        self.check_path([(120, 80), (160, 70), (360, 20), (440, 0), (680, 0), (900, 0)])

    def test_high_ground_transitions_and_edges(self):
        self.heights = [-30, 0, 0, -30, -30, 0, 0, 0, -30]
        self.check_path([(30, -30), (80, -15), (120, 0), (240, -15), (280, -30),
                         (360, -30), (400, -15), (440, 0), (690, -30)])

    def test_other_bowling_plants_and_garden_keep_native_height_check(self):
        for seed, playing in [('wallnut', True), ('giant', False)]:
            self.plant.mSeedType = seed
            self.plant.IsInPlay = lambda: playing
            self.assertEqual(self.row_y(340, self.plant), 340)
            self.assertEqual(self.plant.mY, 320)
