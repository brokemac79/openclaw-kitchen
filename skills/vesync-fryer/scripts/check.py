from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, patch
import asyncio, unittest
import fryer


class Guard(unittest.IsolatedAsyncioTestCase):
    async def test_guard(self):
        a, b = [
            Obj(
                connection_status="online",
                cook_status="ready",
                device_status="off",
                cook_set_temp=180,
                cook_set_time=300,
                temp_unit="c",
            )
            for _ in range(2)
        ]
        f = Obj(
            state_chamber_1=a,
            state_chamber_2=b,
            sync_chambers=True,
            update=AsyncMock(),
            set_chamber_modes=AsyncMock(return_value=True),
        )
        args = ["stage", "180", "5", "180", "5"]
        await fryer.run(f, ["status"])
        with self.assertRaises(SystemExit):
            await fryer.run(f, args)
        f.set_chamber_modes.assert_not_called()

        async def arm(*args, **kwargs):
            self.assertTrue(kwargs["ready_start"])
            a.cook_status = b.cook_status = "ready"
            return True

        f.set_chamber_modes.side_effect = arm
        with patch.object(asyncio, "sleep", AsyncMock()):
            a.cook_status = b.cook_status = "standby"
            await fryer.run(f, args)
            a.cook_status = b.cook_status = "standby"
            b.cook_set_time = 30
            with self.assertRaises(SystemExit):
                await fryer.run(f, args)


unittest.main()
