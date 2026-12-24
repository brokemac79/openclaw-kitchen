---
name: vesync-fryer
description: Check a compatible VeSync dual-drawer fryer or stage explicitly requested Air Fry settings for physical Start.
---
Run ~/.config/kitchen/vesync/bin/python {baseDir}/scripts/fryer.py status first. Never reveal credentials or change a ready, running or offline fryer. A status request is read-only.
Only for an authorised programme with confirmed settings run the same command replacing status with stage TOP_C TOP_MIN BOTTOM_C BOTTOM_MIN (integer arguments). Verify drawer order and food instructions first. Each preheat or cooking stage needs a separate request.
Report both readbacks and sync. Only when verified ready, tell the user to check the drawers and press physical Start. If uncertain, read status; don't retry automatically. Setpoints do not establish doneness. Never start remotely.
