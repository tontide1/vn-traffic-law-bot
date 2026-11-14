# Deploy một origin (vé p8/05)

Ứng dụng chạy **một origin**: nginx phục vụ SPA và proxy `/api` (SSE) sang FastAPI; PostgreSQL
và Qdrant là service riêng trong cùng compose network. Client chỉ thấy một host, nên cookie
phiên `SameSite=Lax` hoạt động mà không cần CORS (ADR-0008 addendum).

```
trình duyệt ──► web (nginx :8080) ─┬─► /            → SPA trong frontend/dist
                                   └─► /api/…       → api (uvicorn :8765) ─┬─► postgres
                                                                          └─► qdrant
```

## 5 lệnh chạy tay

```bash
cp .env.example .env          # 1. điền GUEST_IP_SECRET, LLM_MODEL, OPENROUTER_API_KEY,
                              #    ADMIN_EMAIL + ADMIN_PASSWORD (để bootstrap seed admin)
make up                       # 2. build image → postgres/qdrant → bootstrap → api + web (chờ healthy)
make bootstrap                # 3. chạy lại job dữ liệu khi cần (idempotent, không embed lại nếu đủ)
make smoke                    # 4. /api/health 200 + một lượt SSE thật qua nginx
make down                     # 5. tắt máy chủ (volume giữ nguyên dữ liệu; `down -v` mới xoá)
```

`make logs` theo dõi log mọi service. Đổi cổng/stack song song bằng
`COMPOSE_FILE=docker-compose.yml:override.yml COMPOSE_PROJECT_NAME=<khác> make up`.

`make smoke` cần một khoá LLM có hiệu lực: từ vé p8/03, không có `OPENROUTER_API_KEY` ở đâu thì
`POST /api/chat` phát `error` + `done` ngay (không qua analyzer), nên smoke báo thiếu event
`analyzing` kèm gợi ý cấu hình khoá — đúng hợp đồng, không phải lỗi nginx.

## Kích thước và thời gian đo trên máy này (Arch, GTX 1660 SUPER, driver 615.78.08)

| Phép đo | Số thật |
|---|---|
| `docker build` (cold, `--no-cache`) | **231 s** |
| Build context | **33,9 MB** (repo 317 MB; `.dockerignore` loại `.env*`, `reference/`, `docs/corpus/sources`) |
| Image `traffic-law-api` | `docker image ls` **14,1 GB**; nội dung rootfs `/app` 5,9 GB + `/models` 2,2 GB + `/usr` 163 MB |
| Image `traffic-law-web` | **94,3 MB** |
| `make up` từ volume sạch | **841 s** (nhúng 3.190 chunk lần đầu, peak VRAM 1.714 MB) |
| `make bootstrap` lần 2 | **4 s**, exit 0 |
| `make down && make up` (giữ volume) | **111 s**, dữ liệu còn nguyên |

## 6 bẫy đã gặp

1. **PG rỗng hoặc Qdrant lệch ⇒ API từ chối khởi động** (`CorpusMismatchError`: artifact, Qdrant
   và PG phải cùng một Bản corpus). Vì vậy `make up` chạy `bootstrap` **trước** khi dựng `api`;
   nếu tự dựng tay, phải theo đúng thứ tự đó.
2. **nginx cache IP của container.** `proxy_pass http://api:8765;` phân giải một lần lúc nginx
   khởi động ⇒ container `api` bị tạo lại là IP đổi và mọi request trả `502 Host is unreachable`.
   Config dùng `resolver 127.0.0.11 valid=10s` + biến `$api_upstream` để phân giải lại mỗi request.
3. **SSE chỉ sống nếu tắt buffer.** Thiếu `proxy_buffering off` thì stream vẫn 200 nhưng về một
   cục; `proxy_read_timeout` mặc định 60 s cắt lượt dài (app cho phép 180 s). Đo được: upstream
   chậm 6 s ⇒ `analyzing` tới ngay, `evidence` tới sau 5,8 s (không bị gom).
4. **Image phải giữ layout repo.** `corpus/build.py` và `retrieval/retriever.py` tính đường dẫn
   artifact/toml bằng `Path(__file__).parents[3]`, nên image cài project ở dạng **editable**
   (`/app/src`, `/app/docs/corpus`). Thêm `--no-editable` là app không tìm thấy Bản corpus.
5. **`chown -R /app` làm image phình gấp đôi.** Mỗi lần chown là một tầng mới ghi lại toàn bộ file
   (+8,6 GB đo được). Image chỉ `useradd` rồi `USER app`; thư mục image vốn chỉ đọc với app.
6. **GPU: thiếu NVIDIA Container Toolkit thì `gpus: all` báo lỗi khó hiểu**
   (`failed to discover GPU vendor from CDI: no known GPU vendor found`). Cần
   `nvidia-container-toolkit` + CDI spec (`/var/run/cdi/nvidia.yaml`) rồi restart docker;
   kiểm nhanh: `docker run --rm --gpus all <image> python -c "import torch;print(torch.cuda.is_available())"`.

`docker compose config` không in giá trị từ `env_file` (chỉ in tên tệp), nên secret phải nằm trong
`.env` + `env_file:` — **không** khai trong `environment:` (khai ở đó là `config` in ra giá trị).

## Tunnel (stretch, không thuộc đường ship)

`docker compose --profile tunnel up -d` chạy thêm `cloudflare/cloudflared` với `TUNNEL_TOKEN`
trong `.env`, trỏ về `http://web:80`. **Quick tunnel không dùng được**: Cloudflare ghi rõ quick
tunnel không hỗ trợ SSE (research 02), nên phải là named tunnel + tên miền trên Cloudflare. Trước
khi mở cho người ngoài cần Cloudflare Access cho `/api/admin*` (hoặc rate limit đăng nhập của
vé p8/06).
