# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import unittest
from dataclasses import replace

from avaturn_live_streamer.constant import RENDERER_SPEECH_SAMPLE_RATE, VIDEO_FPS
from avaturn_live_streamer.renderer.config import RendererClientConfig, configure_renderer_client
from avaturn_live_streamer.renderer.interface import RenderConfig, RendererRequest
from avaturn_live_streamer.types import PixelFormat


class MockRendererTests(unittest.IsolatedAsyncioTestCase):
    async def test_configured_mock_streams_both_pixel_formats(self):
        samples = 3 * RENDERER_SPEECH_SAMPLE_RATE // VIDEO_FPS
        width, height = 8, 4
        for pixel_format, frame_bytes in (
            (PixelFormat.YUV_I420, 48),
            (PixelFormat.YUV_I420_STACKED_ALPHA, 96),
        ):
            with self.subTest(pixel_format=pixel_format):
                client = configure_renderer_client(RendererClientConfig(mode="mock"), "avtrn-1")
                request = RendererRequest(
                    current_chunk=bytes(2 * samples),
                    future_chunk=b"",
                    current_chunk_listen=b"",
                    future_chunk_listen=b"",
                    timestamp_global=0,
                    state=None,
                    config=RenderConfig("fixture", "transparent", pixel_format, width, height),
                )
                async with client.generate(request) as response:
                    frames = [frame async for frame in response.frame_generator]
                    state = await response.state
                    self.assertEqual(response.num_frames, 3)
                self.assertEqual([len(frame) for frame in frames], [frame_bytes] * 3)
                self.assertEqual(state, b"0")
                if pixel_format.has_alpha:
                    alpha_start = height * width
                    alpha_row = frames[0][alpha_start : alpha_start + width]
                    self.assertEqual((alpha_row[0], alpha_row[-1]), (16, 235))

                async with client.generate(replace(request, current_chunk=b"", state=state)) as response:
                    self.assertEqual([frame async for frame in response.frame_generator], [])
                    self.assertEqual(response.num_frames, 0)
                    self.assertEqual(await response.state, b"1")
