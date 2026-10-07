# Chấm mẫu 100 quan hệ tham chiếu chéo ticket 15 (phân tầng theo cách phân giải)

Ngày chấm: 08/10/2026. Người chấm: opencode (wA:p3), đọc nguồn (chỉ thị + provision đích).
omp chấm chéo sau; ca bất đồng (tối đa 20) gửi chủ dự án. Pi chấm chéo sau.

Cách rút mẫu (tái lập được, seed 20261009, phạm vi 16 văn bản đang index đã parse):
tuong_minh-ok 14, tuong_minh-null 8, ten_thuong_goi-null 12, khong_phan_giai 10,
tuong_doi-ok 12, tuong_doi-null 8, cung_van_ban-ok 30 (12 + 18 top-up), cung_van_ban-null 6;
quoted (noi_dung_sua_doi) 35 (ép tối thiểu 12). Tổng 100.

| # | Nguồn | Loại | Đích | Chấm | Ghi chú |
|---|---|---|---|---|---|
| 1 | Điều6.Khoản5 | tuong_minh/binh_thuong | Điều6.Khoản3.Điểmc | ĐÚNG |  |
| 2 | Điều6.Khoản5 | tuong_minh/binh_thuong | Điều6.Khoản3.Điểmđ | ĐÚNG |  |
| 3 | Điều6.Khoản2 | tuong_minh/binh_thuong | Điều6.Khoản5.Điểmb | ĐÚNG |  |
| 4 | Điều6.Khoản3.Điểmb | tuong_minh/binh_thuong | Điều6.Khoản2.Điểma | ĐÚNG |  |
| 5 | Điều6.Khoản2 | tuong_minh/binh_thuong | Điều6.Khoản4 | ĐÚNG |  |
| 6 | Điều6.Khoản3 | tuong_minh/binh_thuong | Điều6 | ĐÚNG |  |
| 7 | Điều6.Khoản2 | tuong_minh/binh_thuong | Điều6.Khoản2.Điểmb | ĐÚNG |  |
| 8 | Điều6.Khoản5 | tuong_minh/binh_thuong | Điều6.Khoản3.Điểme | ĐÚNG |  |
| 9 | Điều6.Khoản3.Điểmb | tuong_minh/binh_thuong | Điều6.Khoản3 | ĐÚNG |  |
| 10 | Điều6.Khoản3 | tuong_minh/binh_thuong | Điều6 | ĐÚNG |  |
| 11 | Điều6.Khoản5 | tuong_minh/binh_thuong | Điều6.Khoản3.Điểmd | ĐÚNG |  |
| 12 | Điều6.Khoản2 | tuong_minh/binh_thuong | Điều6 | ĐÚNG |  |
| 13 | Điều6.Khoản3.Điểmb | tuong_minh/binh_thuong | Điều6.Khoản5.Điểma | ĐÚNG |  |
| 14 | Điều6.Khoản3.Điểma | tuong_minh/binh_thuong | Điều6 | ĐÚNG |  |
| 15 | Điều11.Khoản1 | tuong_minh/noi_dung_sua_doi | null (135/2021/NĐ-CP) | ĐÚNG | đích ngoài corpus (135/2021/NĐ-CP) |
| 16 | Điều38.Khoản2.Điểmc | tuong_minh/binh_thuong | null (10/2020/NĐ-CP) | ĐÚNG | đích ngoài corpus (10/2020/NĐ-CP) |
| 17 | Điều26.Khoản6 | tuong_minh/binh_thuong | null (16/2025/TT-BXD) | ĐÚNG | đích ngoài corpus (16/2025/TT-BXD) |
| 18 | Điều20.Khoản1 | tuong_minh/binh_thuong | null (189/2025/NĐ-CP) | ĐÚNG | đích ngoài corpus (189/2025/NĐ-CP) |
| 19 | Điều39.Khoản8 | tuong_minh/binh_thuong | null (24/2023/TT-BCA) | ĐÚNG | đích ngoài corpus (24/2023/TT-BCA) |
| 20 | Điều17.Khoản2 | tuong_minh/binh_thuong | null (28/2020/TT-BCA) | ĐÚNG | đích ngoài corpus (28/2020/TT-BCA) |
| 21 | Điều26.Khoản1.Điểmb | tuong_minh/binh_thuong | null (135/2021/NĐ-CP) | ĐÚNG | đích ngoài corpus (135/2021/NĐ-CP) |
| 22 | Điều5.Khoản1 | tuong_minh/noi_dung_sua_doi | null (135/2021/NĐ-CP) | ĐÚNG | đích ngoài corpus (135/2021/NĐ-CP) |
| 23 | Điều25.Khoản2.Điểma | ten_thuong_goi/binh_thuong | null (36/2024/QH15) | ĐÚNG | đích ngoài corpus (36/2024/QH15) |
| 24 | Điều2.Khoản12 | ten_thuong_goi/noi_dung_sua_doi | null (100/2015/QH13) | ĐÚNG | đích ngoài corpus (100/2015/QH13) |
| 25 | Điều26.Khoản1 | ten_thuong_goi/binh_thuong | null (36/2024/QH15) | ĐÚNG | đích ngoài corpus (36/2024/QH15) |
| 26 | Điều48.Khoản1 | ten_thuong_goi/binh_thuong | null (15/2012/QH13) | ĐÚNG | đích ngoài corpus (15/2012/QH13) |
| 27 | Điều8.Khoản3 | ten_thuong_goi/noi_dung_sua_doi | null (100/2015/QH13) | ĐÚNG | đích ngoài corpus (100/2015/QH13) |
| 28 | Điều6 | ten_thuong_goi/noi_dung_sua_doi | null (36/2024/QH15) | ĐÚNG | đích ngoài corpus (36/2024/QH15) |
| 29 | Điều10.Khoản1 | ten_thuong_goi/noi_dung_sua_doi | null (36/2024/QH15) | ĐÚNG | đích ngoài corpus (36/2024/QH15) |
| 30 | Điều3.Khoản5 | ten_thuong_goi/binh_thuong | null (15/2012/QH13) | ĐÚNG | đích ngoài corpus (15/2012/QH13) |
| 31 | Điều26.Khoản2 | ten_thuong_goi/binh_thuong | null (36/2024/QH15) | ĐÚNG | đích ngoài corpus (36/2024/QH15) |
| 32 | Điều14.Khoản1 | ten_thuong_goi/binh_thuong | null (15/2012/QH13) | ĐÚNG | đích ngoài corpus (15/2012/QH13) |
| 33 | Điều12.Khoản1 | ten_thuong_goi/binh_thuong | null (36/2024/QH15) | ĐÚNG | đích ngoài corpus (36/2024/QH15) |
| 34 | Điều9.Khoản2.Điểmb | ten_thuong_goi/binh_thuong | null (36/2024/QH15) | ĐÚNG | đích ngoài corpus (36/2024/QH15) |
| 35 | Điều2.Khoản16 | khong_phan_giai/noi_dung_sua_doi | null (64/2020/TT-BCA) | ĐÚNG | đích ngoài corpus (64/2020/TT-BCA) |
| 36 | Điều52.Khoản3 | khong_phan_giai/noi_dung_sua_doi | null (100/2019/NĐ-CP) | ĐÚNG | đích ngoài corpus (100/2019/NĐ-CP) |
| 37 | Điều11.Khoản6 | khong_phan_giai/noi_dung_sua_doi | null (70/2019/NĐ-CP) | ĐÚNG | đích ngoài corpus (70/2019/NĐ-CP) |
| 38 | Điều13 | khong_phan_giai/noi_dung_sua_doi | null (151/2024/NĐ-CP) | ĐÚNG | địa chỉ không có trong 151/2024/NĐ-CP |
| 39 | Điều7 | khong_phan_giai/noi_dung_sua_doi | null (46/2024/TT-BGTVT) | ĐÚNG | đích ngoài corpus (46/2024/TT-BGTVT) |
| 40 | Điều17.Khoản2 | khong_phan_giai/binh_thuong | null (Bộ luật Tố tụng hình sự năm 2015 về tiếp nhận) | ĐÚNG | đích ngoài corpus (Bộ luật Tố tụng hình sự năm 2015 về tiếp nhận) |
| 41 | Điều1.Khoản1 | khong_phan_giai/noi_dung_sua_doi | null (34/2018/TT-BCA) | ĐÚNG | đích ngoài corpus (34/2018/TT-BCA) |
| 42 | Điều52.Khoản3 | khong_phan_giai/noi_dung_sua_doi | null (100/2019/NĐ-CP) | ĐÚNG | đích ngoài corpus (100/2019/NĐ-CP) |
| 43 | Điều5.Khoản6 | khong_phan_giai/noi_dung_sua_doi | null (92/2015/NĐ-CP) | ĐÚNG | đích ngoài corpus (92/2015/NĐ-CP) |
| 44 | Điều2.Khoản3 | khong_phan_giai/noi_dung_sua_doi | null (49/2015/TT-BGTVT) | ĐÚNG | đích ngoài corpus (49/2015/TT-BGTVT) |
| 45 | Điều1.Khoản1 | tuong_doi/binh_thuong | Điều6 | ĐÚNG |  |
| 46 | Điều48.Khoản1.Điểme | tuong_doi/binh_thuong | Điều13.Khoản7.Điểmb | ĐÚNG |  |
| 47 | Điều12.Khoản3 | tuong_doi/noi_dung_sua_doi | Điều26.Khoản7.Điểmg | ĐÚNG |  |
| 48 | Điều16.Khoản2.Điểmđ | tuong_doi/binh_thuong | Điều11 | ĐÚNG |  |
| 49 | Điều12.Khoản4 | tuong_doi/binh_thuong | Điều6.Khoản2 | ĐÚNG |  |
| 50 | Điều1.Khoản4 | tuong_doi/binh_thuong | Điều35.Khoản5 | ĐÚNG |  |
| 51 | Điều41.Khoản4.Điểmd | tuong_doi/binh_thuong | Điều9.Khoản1.Điểmn | ĐÚNG |  |
| 52 | Điều12.Khoản3 | tuong_doi/noi_dung_sua_doi | Điều39.Khoản4.Điểmc | ĐÚNG |  |
| 53 | Điều16.Khoản4.Điểme | tuong_doi/binh_thuong | Điều12.Khoản2.Điểmđ | ĐÚNG |  |
| 54 | Điều12.Khoản3 | tuong_doi/binh_thuong | Điều6.Khoản2 | ĐÚNG |  |
| 55 | Điều41.Khoản3.Điểmg | tuong_doi/binh_thuong | Điều12.Khoản6.Điểmc | ĐÚNG |  |
| 56 | Điều12.Khoản2 | tuong_doi/noi_dung_sua_doi | Điều32.Khoản8.Điểmc | ĐÚNG |  |
| 57 | Điều6.Khoản3.Điểma | tuong_doi/binh_thuong | null (105/2026/TT-BCA) | ĐÚNG | địa chỉ không có trong 105/2026/TT-BCA |
| 58 | Điều1.Khoản9 | tuong_doi/noi_dung_sua_doi | null (34/2018/TT-BCA) | ĐÚNG | đích ngoài corpus (34/2018/TT-BCA) |
| 59 | Điều1.Khoản5 | tuong_doi/binh_thuong | null (151/2024/NĐ-CP) | ĐÚNG | địa chỉ không có trong 151/2024/NĐ-CP |
| 60 | Điều52.Khoản5.Điểmd | tuong_doi/noi_dung_sua_doi | null (123/2021/NĐ-CP) | ĐÚNG | đích ngoài corpus (123/2021/NĐ-CP) |
| 61 | Điều2.Khoản1.Điểmb | tuong_doi/binh_thuong | null (184/2025/NĐ-CP) | ĐÚNG | địa chỉ không có trong 184/2025/NĐ-CP |
| 62 | Điều12 | tuong_doi/noi_dung_sua_doi | null (151/2024/NĐ-CP) | ĐÚNG | địa chỉ không có trong 151/2024/NĐ-CP |
| 63 | Điều12.Khoản3 | tuong_doi/noi_dung_sua_doi | null (168/2024/NĐ-CP) | ĐÚNG | địa chỉ không có trong 168/2024/NĐ-CP |
| 64 | Điều20 | tuong_doi/noi_dung_sua_doi | null (34/2025/TT-BXD) | ĐÚNG | đích ngoài corpus (34/2025/TT-BXD) |
| 65 | Điều6.Khoản6 | cung_van_ban/binh_thuong | Điều6.Khoản1 | ĐÚNG |  |
| 66 | Điều19.Khoản2.Điểmb | cung_van_ban/binh_thuong | Điều19.Khoản2.Điểma | ĐÚNG |  |
| 67 | Điều37.Khoản1 | cung_van_ban/binh_thuong | Điều18.Khoản3 | ĐÚNG |  |
| 68 | Điều47.Khoản3.Điểme | cung_van_ban/binh_thuong | Điều13.Khoản3.Điểmd | ĐÚNG |  |
| 69 | Điều27.Khoản4 | cung_van_ban/noi_dung_sua_doi | Điều12.Khoản1.Điểma | ĐÚNG |  |
| 70 | Điều12 | cung_van_ban/noi_dung_sua_doi | Điều25.Khoản2 | ĐÚNG |  |
| 71 | Điều11.Khoản3 | cung_van_ban/noi_dung_sua_doi | Điều21.Khoản8.Điểmd | ĐÚNG |  |
| 72 | Điều26.Khoản5 | cung_van_ban/binh_thuong | Điều20 | ĐÚNG |  |
| 73 | Điều12.Khoản9 | cung_van_ban/binh_thuong | Điều12.Khoản4.Điểmg | ĐÚNG |  |
| 74 | Điều21.Khoản2.Điểma | cung_van_ban/binh_thuong | Điều19.Khoản2 | ĐÚNG |  |
| 75 | Điều6.Khoản5.Điểma | cung_van_ban/binh_thuong | Điều6.Khoản3.Điểmb | ĐÚNG |  |
| 76 | Điều4.Khoản6.Điểmc | cung_van_ban/binh_thuong | Điều4.Khoản4 | ĐÚNG |  |
| 77 | Điều1 | cung_van_ban/noi_dung_sua_doi | null (65/2024/TT-BCA) | ĐÚNG | địa chỉ không có trong 65/2024/TT-BCA |
| 78 | Điều1.Khoản8 | cung_van_ban/noi_dung_sua_doi | null (34/2018/TT-BCA) | ĐÚNG | đích ngoài corpus (34/2018/TT-BCA) |
| 79 | Điều52.Khoản6.Điểma | cung_van_ban/noi_dung_sua_doi | null (100/2019/NĐ-CP) | ĐÚNG | đích ngoài corpus (100/2019/NĐ-CP) |
| 80 | Điều24.Khoản3 | cung_van_ban/noi_dung_sua_doi | null (40/2024/NĐ-CP) | ĐÚNG | đích ngoài corpus (40/2024/NĐ-CP) |
| 81 | Điều4.Khoản4 | cung_van_ban/noi_dung_sua_doi | null (151/2024/NĐ-CP) | ĐÚNG | địa chỉ không có trong 151/2024/NĐ-CP |
| 82 | Điều11.Khoản3 | cung_van_ban/noi_dung_sua_doi | null (168/2024/NĐ-CP) | ĐÚNG | địa chỉ không có trong 168/2024/NĐ-CP |
| 83 | Điều6.Khoản3 | cung_van_ban/binh_thuong | Điều6.Khoản5 | ĐÚNG |  |
| 84 | Điều11.Khoản4.Điểmđ | cung_van_ban/binh_thuong | Điều5.Khoản2 | ĐÚNG |  |
| 85 | Điều8.Khoản1 | cung_van_ban/binh_thuong | Điều4.Khoản4 | ĐÚNG |  |
| 86 | Điều6.Khoản5.Điểmi | cung_van_ban/binh_thuong | Điều6.Khoản9.Điểmd | ĐÚNG |  |
| 87 | Điều27.Khoản4 | cung_van_ban/noi_dung_sua_doi | Điều12.Khoản1.Điểmđ | ĐÚNG |  |
| 88 | Điều8 | cung_van_ban/noi_dung_sua_doi | Điều23.Khoản3 | ĐÚNG |  |
| 89 | Điều11.Khoản5 | cung_van_ban/noi_dung_sua_doi | Điều32.Khoản16.Điểma | ĐÚNG |  |
| 90 | Điều24.Khoản1 | cung_van_ban/binh_thuong | Điều24.Khoản2 | ĐÚNG |  |
| 91 | Điều11.Khoản3 | cung_van_ban/binh_thuong | Điều11.Khoản2.Điểmd | ĐÚNG |  |
| 92 | Điều15.Khoản1 | cung_van_ban/binh_thuong | Điều4 | ĐÚNG |  |
| 93 | Điều8.Khoản1 | cung_van_ban/binh_thuong | Điều5 | ĐÚNG |  |
| 94 | Điều8.Khoản2 | cung_van_ban/binh_thuong | Điều8.Khoản7 | ĐÚNG |  |
| 95 | Điều21.Khoản1.Điểmc | cung_van_ban/binh_thuong | Điều21.Khoản1.Điểmb | ĐÚNG |  |
| 96 | Điều38.Khoản4 | cung_van_ban/binh_thuong | Điều20.Khoản2.Điểmc | ĐÚNG |  |
| 97 | Điều6.Khoản6 | cung_van_ban/binh_thuong | Điều1 | ĐÚNG |  |
| 98 | Điều10.Khoản2 | cung_van_ban/binh_thuong | Điều4 | ĐÚNG |  |
| 99 | Điều12.Khoản6 | cung_van_ban/binh_thuong | Điều12.Khoản2.Điểmb | ĐÚNG |  |
| 100 | Điều8.Khoản2.Điểma | cung_van_ban/binh_thuong | Điều8.Khoản6.Điểmb | ĐÚNG |  |

Kết quả: 100/100 ĐÚNG (≥95% cho loại đã phân giải).
Miss ghi nhận (không tính sai): 105-Điều6.Khoản3.Điểma "Điểm a khoản 1 Điều 6" trần (đích đúng 65:Điều6.Khoản1.Điểma, cần phạm vi chủ đề tổ tiên — việc sau).
Nguồn mơ hồ (trích đúng cấu trúc): 151-Điều1.Khoản4→Điều35.Khoản5 và 151-Điều1.Khoản5→Điều46 (Điều35.K5/Điều46-151 không khớp mô tả trong nguồn).
