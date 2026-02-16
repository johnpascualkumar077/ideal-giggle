"""pytest の共通フィクスチャ。

Pygame の初期化が必要なテストでは ``mock_pygame`` フィクスチャを使う。
ディスプレイを必要としない純粋ロジックテストはそのまま実行できる。
"""

import os
from unittest.mock import MagicMock, patch

import pytest

# SDL がヘッドレス環境でもクラッシュしないようにダミードライバを設定
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


@pytest.fixture()
def mock_pygame():
    """Pygame のディスプレイとサウンドをモックしてヘッドレス実行を可能にする。"""
    with (
        patch("pygame.display.set_mode", return_value=MagicMock()),
        patch("pygame.display.set_caption"),
        patch("pygame.display.flip"),
        patch("pygame.font.SysFont", return_value=MagicMock()),
    ):
        yield
