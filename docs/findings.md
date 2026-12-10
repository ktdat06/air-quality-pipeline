# Findings

Phạm vi phân tích: dữ liệu quá khứ (không gồm dự báo) trong khoảng chung của air
và weather, từ 2026-09-27 09:00 đến 2026-12-10 (giờ VN), khoảng 74 ngày,
**n = 1.784 giờ mỗi tỉnh**. PM2.5 là ước tính mô hình CAMS, không phải số đo trạm.

## 1. PM2.5 trung bình ngày (ảnh chụp một ngày: 2026-12-01)
Truy vấn: `sql/analysis/02_daily_pm25.sql`. Ngưỡng so sánh: hướng dẫn 24 giờ của
WHO (15 µg/m³).

| Tỉnh | Số giờ | PM2.5 TB ngày | PM2.5 max giờ | Vượt WHO |
|---|---|---|---|---|
| HN | 24 | 60,5 | 98,5 | Có |
| HCM | 24 | 37,4 | 103,6 | Không |
| CT | 24 | 19,9 | 27,1 | Không |
| DN | 24 | 13,4 | 16,8 | Không |

Nhận xét: ngày 2026-12-01, HN có trung bình gấp khoảng 4 lần ngưỡng WHO. HCM có
trung bình thấp hơn HN nhưng giờ cao nhất lại cao hơn (103,6 µg/m³), tức là có
một đợt tăng đột biến ngắn trong ngày. Nếu so với QCVN 05:2023/BTNMT
(45 µg/m³ cho 24 giờ), chỉ HN vượt.

Cần bổ sung: đây mới là một ngày, chưa đủ để kết luận cho cả kỳ. Cần chạy bản
tổng hợp theo tỉnh (số ngày vượt ngưỡng trên tổng số ngày, trung bình cả kỳ).

## 2. Giờ cao điểm ô nhiễm
Truy vấn: `sql/analysis/04_peak_hours.sql` (PM2.5 trung bình theo giờ trong ngày,
giờ VN, mỗi giờ khoảng 74–75 mẫu).

| Tỉnh | Hạng 1 | Hạng 2 | Hạng 3 |
|---|---|---|---|
| HN | 01:00 (45,0) | 02:00 (44,9) | 03:00 (44,7) |
| CT | 06:00 (33,4) | 05:00 (31,7) | 04:00 (30,6) |
| HCM | 06:00 (32,7) | 22:00 (32,2) | 23:00 (32,1) |
| DN | 12:00 (16,6) | 13:00 (16,3) | 11:00 (15,8) |

Nhận xét: HN, CT và HCM có PM2.5 cao nhất vào ban đêm hoặc sáng sớm, phù hợp với
việc lớp khí quyển sát mặt đất mỏng và ít đối lưu vào thời điểm này. DN là ngoại
lệ: đỉnh rơi vào buổi trưa và mức PM2.5 thấp hơn hẳn ba tỉnh còn lại.

Lưu ý: chênh lệch giữa ba giờ đứng đầu rất nhỏ (HN 0,3; HCM 0,6; DN 0,8 µg/m³).
Bảng top 3 không cho biết biên độ ngày–đêm; cần so giờ cao nhất với giờ thấp
nhất trước khi khẳng định một tỉnh có "giờ cao điểm" rõ rệt, nhất là DN.

## 3. Gió, mưa và PM2.5
Truy vấn: `sql/analysis/03_rain_wind_vs_pm25.sql` (hệ số tương quan Pearson theo
giờ, n = 1.784 mỗi tỉnh).

| Tỉnh | r (gió, PM2.5) | r (mưa, PM2.5) |
|---|---|---|
| HN | −0,49 | −0,13 |
| CT | −0,46 | −0,17 |
| HCM | −0,36 | 0,01 |
| DN | 0,10 | −0,12 |

Nhận xét:
- Gió: tương quan âm mức trung bình ở HN, CT, HCM (giờ gió mạnh thường có PM2.5
  thấp hơn). DN gần như không có tương quan, cùng với giờ cao điểm khác biệt ở
  mục 2 cho thấy DN có cơ chế khác ba tỉnh còn lại. Đây là điểm cần tìm hiểu
  thêm, chưa đủ căn cứ để giải thích.
- Mưa: tương quan yếu ở cả 4 tỉnh (|r| ≤ 0,17). Hệ số Pearson không phù hợp lắm
  với lượng mưa theo giờ vì phần lớn các giờ có giá trị 0; so sánh theo nhóm
  (không mưa / mưa nhỏ / mưa vừa) sẽ cho kết quả dễ đọc hơn.

Giới hạn:
- Tương quan không phải nhân quả. CAMS dùng chính trường gió và mưa của mô hình
  khí tượng để tính khuếch tán và rửa trôi, nên kết quả phản ánh hành vi của mô
  hình.
- Giờ trong ngày là biến gây nhiễu: gió thường mạnh vào buổi trưa, cũng là lúc
  PM2.5 thấp do đối lưu mạnh.

## Phạm vi dữ liệu
Backfill bằng `past_days=92` ngày 2026-12-10. Air có từ 2026-09-09; weather chỉ có
giá trị từ 2026-09-27 09:00 (441 giờ đầu rỗng ở mọi biến, bị loại ở transform).
Không lấp bằng Historical API để tránh ghép hai mô hình khác nhau. Kỳ phân tích
(cuối tháng 9 đến tháng 12) là đầu mùa khô ở miền Bắc và cuối mùa mưa ở miền Nam,
nên so sánh giữa các tỉnh chịu ảnh hưởng của mùa và không đại diện cho cả năm.
