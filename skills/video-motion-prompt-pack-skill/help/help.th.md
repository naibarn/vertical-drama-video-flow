# คู่มือ Skill: Video Motion Prompt Pack Builder สำหรับ Veo 3.1

Skill นี้รับ storyboard + ภาพตั้งต้น 9 ภาพ แล้วสร้าง prompt วิดีโอรายคลิปสำหรับ Veo 3.1 พร้อมแผนรวมคลิปเป็นวิดีโอ 60 วินาที

## Flow ที่แนะนำ
ใช้ภาพ 9 ภาพจาก storyboard เป็น first/last frame pairs:

```text
ภาพ 1 → ภาพ 2 = clip 1
ภาพ 2 → ภาพ 3 = clip 2
...
ภาพ 8 → ภาพ 9 = clip 8
```

จากนั้นตัดรวมเป็น 60 วินาที

## Output
- prompt วิดีโอรายคลิปสำหรับ Veo 3.1
- first frame / last frame reference ต่อคลิป
- native audio / ambience instruction
- assembly manifest
- repair loop

## หมายเหตุ
เวอร์ชันนี้ตัด Sora/OpenAI video ออกจาก provider หลักแล้ว และใช้ Veo 3.1 เป็น default
