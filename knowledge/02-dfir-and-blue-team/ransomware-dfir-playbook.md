# Ransomware Incident Response Playbook (Dot-to-Dot)

แนวทางรับมือเหตุ Ransomware อย่างเป็นระบบ ลดโอกาสทำลายหลักฐานทางดิจิทัลโดยไม่ตั้งใจ

## 1. Containment — หยุดการแพร่กระจายโดยไม่ทำลายหลักฐาน
- **แยกเครื่องออกจากเครือข่าย (Network Isolation):** ถอดสาย LAN / ปิด Wi-Fi หรือใช้คำสั่ง Isolate ผ่าน EDR/Firewall — **ห้ามรีสตาร์ตหรือปิดเครื่องทันที (Do NOT Power Off)** หากยังไม่ได้เก็บ Memory Dump เพราะข้อมูลใน RAM (เช่น Process ของมัลแวร์, กุญแจชั่วคราว, Network Socket) จะหายไปทั้งหมด
- **ปิดการใช้งานบัญชีต้องสงสัย:** ระงับ Account / Service Account / Token ที่ถูกใช้รันคำสั่งผิดปกติ และตรวจสอบ Domain Controller (AD) ว่ามีการสร้างบัญชีแฝงหรือไม่
- **ป้องกัน Lateral Movement:** ปิดพอร์ตที่ไม่จำเป็นชั่วคราว เช่น SMB (`445`), RDP (`3389`), WinRM (`5985`/`5986`) ระหว่าง Subnet

## 2. Evidence Collection — เก็บหลักฐานทางดิจิทัล (DFIR)
- **Volatile Data (เก็บก่อน):** Memory Dump (`RAM`), รายการ Process ที่กำลังรัน, Active Network Connections, Logged-on Users
- **Disk & Logs:**
  - ทำ Forensic Image หรือ Snapshot ของเครื่อง/VM ต้นเหตุ
  - รวบรวม Windows Event Logs (`Security.evtx`, `System.evtx`, `Microsoft-Windows-PowerShell/Operational.evtx`, `Sysmon`)
  - เก็บ Ransom Note (ไฟล์เรียกค่าไถ่) และ Hash (`SHA-256`) ของไฟล์ Binary ต้องสงสัยเพื่อตรวจสอบกับฐานข้อมูล Threat Intel / No More Ransom
  - เก็บ Firewall / VPN / Proxy Logs เพื่อหา **Initial Access Vector** (เข้าทางไหน เช่น ช่องโหว่ VPN, Phishing, รหัสผ่าน RDP รั่ว)

## 3. Eradication & Recovery — กำจัดและกู้คืนอย่างปลอดภัย
- ตรวจสอบจุดฝังตัวถาวร (Persistence) เช่น Scheduled Tasks, Services, Registry Run Keys, WMI Subscriptions
- อุดช่องโหว่ต้นเหตุ (Patch / เปลี่ยนรหัสผ่านทั้งหมด / เปิด MFA) ก่อนนำเครื่องกลับเข้าเครือข่าย
- กู้คืนข้อมูลจาก **Offline / Immutable Backup** ที่ผ่านการสแกนแล้วว่าไม่ติดมัลแวร์

## 4. Legal & Reporting — การแจ้งเหตุตามกฎหมายไทย
- ประเมินระดับผลกระทบตาม **พ.ร.บ.ไซเบอร์ (CSA)** หากเข้าข่ายหน่วยงานรัฐ/CII หรือกระทบความมั่นคง ให้ประสาน **สกมช. / ThaiCERT**
- ประเมินว่ามีการขโมยข้อมูลส่วนบุคคล (Double Extortion / Data Exfiltration) หรือไม่ — หากมี ต้องแจ้ง **สคส. (PDPC) ภายใน 72 ชั่วโมง** ตาม **PDPA**
