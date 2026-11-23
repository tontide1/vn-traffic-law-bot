# Hình UML của báo cáo KLTN

Nguồn PlantUML + script render cho các sơ đồ của cuốn báo cáo (mẫu IUH, 5 chương).
Ảnh đã render nằm ở `../../` (`hinh/*.svg`, `hinh/*.png`) để `main.tex` chèn thẳng bằng
`\includegraphics`.

## Cài PlantUML (một lần, không cần quyền root)

```bash
mkdir -p ~/.local/share/plantuml && cd ~/.local/share/plantuml
curl -sSL -o plantuml-1.2026.10.jar \
  https://github.com/plantuml/plantuml/releases/download/v1.2026.10/plantuml-1.2026.10.jar
sha256sum plantuml-1.2026.10.jar   # e9bc9e6b2eb715e8c0c929f3dcb5fc1923be13f37599b09c293c66d354e88686
java -jar plantuml-1.2026.10.jar -version
```

Cần Java 17+ và graphviz (`dot`) cho sơ đồ lớp/trạng thái. Máy dựng tài liệu này:
Omarchy (Arch), Java 27, graphviz 16.1.0, Arial có sẵn (`style.puml` khai Arial;
máy thiếu Arial thì PlantUML rơi về font hệ thống, chữ Việt vẫn đúng dấu).

## Skill plantuml

```bash
npx skills add SpillwaveSolutions/plantuml --copy -a pi   # → .agents/skills/plantuml
```

Skill dạy cú pháp từng loại sơ đồ, `references/troubleshooting/*` cho lỗi cú pháp, và
`scripts/convert_puml.py` để convert. Nhưng **không phải câu nào cũng đúng với bản
ghim 1.2026.10** — ba điểm đã kiểm bằng cách render thử rồi soi màu trong SVG
(23/11/2026):

- `entityRelationshipDiagram { entity { … } }` **không phải selector hợp lệ**; sơ đồ dữ
  liệu phải dùng `classDiagram { class { … } }`. Sai selector thì PlantUML **không báo
  lỗi**, hình vẫn ra nhưng mất style — đừng tin "render xong là đúng".
- `<style>` bị **bỏ qua hoàn toàn với sơ đồ ca sử dụng** (`usecaseDiagram { usecase { … } }`).
  Vì vậy `style.puml` dùng `skinparam` cho mọi hình: một cơ chế chạy được ở cả 5 hình
  an toàn hơn hai cơ chế mà một cái im lặng không có tác dụng.
- `<style>` có tác dụng với lớp/dữ liệu, thành phần, trạng thái, hoạt động, tuần tự.
  Khi làm hình mới thuộc các loại này thì dùng `<style>` cũng được, miễn kiểm bằng mắt.

## Render

```bash
./render.sh                                  # tất cả
./render.sh 04-kien-truc-thanh-phan.puml      # một hình
PLANTUML_JAR=/duong/dan/khac.jar ./render.sh  # dùng jar khác
```

Script in bề rộng từng hình và **cỡ chữ ước tính khi in**: hình rộng W px đặt ở bề rộng
16 cm thì chữ 20 px còn `20 × 453 / W` pt. Ngưỡng: **≥ 7,5 pt** (W ≤ 1200 px). Rộng hơn
thì **tách hình**, không thu nhỏ chữ.

Bề rộng chèn nên chọn theo hình, đừng mặc định `\textwidth`: muốn chữ trong hình
~10 pt (ngang chữ thân bài) thì chèn ở `0,0177 × W` cm — hình 614 px chèn 11 cm,
hình 950 px chèn 17 cm thì quá khổ, nên vẽ lại cho gọn thay vì phóng to. Chiều cao
tương ứng = `H × bề rộng chèn / W`, chừa chỗ cho caption.

## Luật hình

- In A4 **đen trắng** vẫn đọc được: phân biệt bằng nét liền/đứt và thứ tự, không bằng màu.
- Một màu nhấn duy nhất (`#FBEDE7` nền + `#B4491F` viền), chỉ cho phần là đóng góp của đồ án.
- Chữ trong hình là **tiếng Việt tự nhiên**: "tìm theo từ khoá", "xếp lại thứ tự ứng viên",
  "kiểm tra trích dẫn". Không đưa mã biến thể, tên tệp, tên bảng nội bộ vào hình; riêng sơ đồ
  dữ liệu thì giữ **tên bảng thật** vì đó là thiết kế cơ sở dữ liệu.
- Caption một dòng trong `main.tex`, ví dụ `\caption{Sơ đồ ca sử dụng tổng quát.}`.

## Danh sách hình

Số ở đầu tên tệp = **thứ tự xuất hiện trong báo cáo**; đổi thứ tự thì đổi tên tệp và
render lại. Cột "mục" theo khung 8 mục của mẫu KLTN (`main.tex`, chương "BỐ CỤC").

| # | tệp nguồn | loại | mục báo cáo | trạng thái |
|---|---|---|---|---|
| 1 | `01-use-case-tong-quat.puml` | ca sử dụng | Phân tích yêu cầu | xong |
| 2 | `02-use-case-chi-tiet.puml` | ca sử dụng | Phân tích yêu cầu | xong |
| 3 | `03-erd-kho-van-ban.puml` | dữ liệu | Thiết kế hệ thống | xong |
| 4 | `04-erd-nguoi-dung-hoi-thoai.puml` | dữ liệu | Thiết kế hệ thống | xong |
| 5 | `05-erd-cau-hinh-nhat-ky.puml` | dữ liệu | Thiết kế hệ thống | xong |
| 6 | `06-kien-truc-thanh-phan.puml` | thành phần | Thiết kế hệ thống | xong |
| 7 | `07-tuan-tu-luot-hoi.puml` | tuần tự | Thiết kế hệ thống | xong |
| 8 | `08-tuan-tu-dang-nhap.puml` | tuần tự | Thiết kế hệ thống | xong |
| 9 | `09-trang-thai-luot-hoi.puml` | trạng thái | Thiết kế hệ thống | xong |
| 10 | `10-lop-mien.puml` | lớp | Thiết kế hệ thống | xong |
| 11 | `11-trien-khai.puml` | triển khai | Hiện thực và triển khai | xong |
| 12 | `12-hoat-dong-kiem-tra-trich-dan.puml` | hoạt động | Đánh giá (RQ3) | xong |
| 13 | `13-cay-van-ban-doan-trich.puml` | cây | Đánh giá (RQ4) | xong |
| 14 | `14-lop-phong-thu-injection.puml` | lớp phòng thủ | Đánh giá (an toàn) | xong |
| 15 | `15-gantt-tien-do.puml` | tiến độ | Giới thiệu / kế hoạch | xong |

## Quy ước kỹ thuật (rút ra khi dựng 5 hình đầu)

- **Chữ 20 px**, không nhỏ hơn. Muốn hình gọn thì **bớt nội dung**, không hạ cỡ chữ.
- **Không lồng khối có tiêu đề** khi có mũi tên đi vào: mũi tên cắt ngang tiêu đề cluster.
  Cách làm đã dùng ở hình 6: đưa các phần bên trong vào **nhãn nhiều dòng** của một thành phần,
  và để các thành phần ngoài cùng nhận cạnh.
- **Ca sử dụng vẽ bằng `linetype polyline`**, không dùng nét trực giao: một tác nhân nối
  hai ca ở hai độ cao khác nhau thì nét trực giao tạo hai khúc gập chồng lên nhau, nhìn
  như sơ đồ rối. Kế thừa vai trò khai `guest <|-up- user` (tam giác rỗng, mũi tên chỉ về
  vai trò gốc) — viết `user -up|> guest` là **sai cú pháp**.
- **Thứ tự ca trong cùng một hạng là ngược với thứ tự khai**: muốn "Đặt câu hỏi" nằm trên
  "Tra cứu văn bản" thì khai `docs` trước `ask`. Đổi thứ tự khai là đổi bố cục ⇒ render lại
  và xem hình, đừng suy từ mã nguồn.
- **Một nút có bốn phụ thuộc thì để bốn phụ thuộc cùng một hạng, dưới nút đó** (hình 6):
  mọi mũi tên đi thẳng xuống, không đường nào cắt qua khối khác. Đã thử hai cách khác và cả hai
  đều tệ hơn: `api -right-> llm` / `-right-> jev` cho hình 1.330 px và mũi tên vòng qua khối;
  còn chen dịch vụ ngoài vào hàng kho dữ liệu thì mũi tên phải bắt qua khối khác.
- **Sơ đồ dữ liệu: bảng cha ở hạng trên, các bảng con cùng hạng dưới** thì cả ba đường nối
  đều ngang, không phải đi vòng qua thẻ khác; `skinparam nodesep` rộng (95) để ba nhánh xuất
  phát từ một bảng không dồn vào một chỗ. Bảng con nào nối ngang với bảng cha là bảng khai
  ở giữa — đổi thứ tự khai là đổi hình.
- **Không đặt nhãn lên cạnh ngắn** giữa hai `entity`: nhãn đè lên danh sách thuộc tính. Giải thích
  (ví dụ "relations nối bằng mã điều khoản, không khoá ngoại") viết trong caption hoặc trong phần văn.
- `hide circle` + `skinparam componentStyle rectangle` + `packageStyle rectangle` đã đặt trong
  `style.puml` để bỏ icon và khung mặc định (in đen trắng không bị mảng màu).
- Màu nhấn chỉ dùng cho phần là đóng góp của đồ án: khai bằng stereotype `<<accent>>`
  (`skinparam component<<accent>> { … }` đã có trong `style.puml`). Chưa hình nào dùng.
- Render lặp lại phải ra **cùng byte**: kiểm bằng `sha256sum` trước/sau khi render lại
  (`render.sh` chạy hai lượt rồi `diff` — đã kiểm 23/11/2026).
- **Xem hình sau khi render**, đừng chỉ đọc mã nguồn: mọi lỗi bố cục ở trên đều lộ ra
  khi nhìn ảnh, còn `.puml` thì trông vẫn hợp lý.

## Nguồn số cho từng hình

`src/traffic_law_chatbot/db/migrations/001…009.sql` (bảng, cột, khoá ngoại) · `docker-compose.yml`
(cổng, volume, service) · `deploy/nginx.conf`, `deploy/nginx.admin.conf` (định tuyến một origin) ·
`docs/architecture-ship.md` (luồng RAG, model, ngưỡng) · `frontend/src/` và `frontend/src/admin/`
(màn hình, tab) · `docs/reports/tien-do-10-11/nguon-so.md` (mọi con số đã công bố).
