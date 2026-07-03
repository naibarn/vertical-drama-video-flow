# คู่มือ Skill: Shot Start Frame Render Planner

Skill นี้รับ `storyboard_handoff_json` จาก Storyboard Shotgrid Generator แล้วสร้างชุดคำสั่งสำหรับภาพตั้งต้น 9 ช็อต

## ใช้เมื่อไร
ใช้หลังจากมี storyboard 3x3 แล้ว และมีภาพตัวละครอ้างอิงพร้อม

## ผลลัพธ์หลัก
- prompt ภาพตั้งต้น 9 ภาพ
- negative prompt
- asset reference ที่ต้องแนบ
- repair prompt เผื่อภาพเพี้ยน
- JSON สำหรับส่งต่อ skill วิดีโอ

## หมายเหตุสำคัญ
ถ้าจะใช้กับ OpenAI Videos API โดยตรง ภาพ start frame ที่มีใบหน้ามนุษย์อาจยังใช้ไม่ได้ตามข้อจำกัดปัจจุบันของ Videos API ดังนั้น skill นี้แยกเป็นขั้นสร้างภาพก่อน และให้ video skill ตัดสินใจอีกทีว่าจะใช้กับ provider ใด
