# torusallreduce-lab

Mô phỏng exact (`Fraction`, thư viện chuẩn thuần) **độ mịn chunk và
cân bằng tải link cho AllReduce trên torus vuông chẵn** — lấy cảm
hứng từ paper *Chunk Granularity and Load Tradeoffs for AllReduce on
Even Square Tori* (Teng Lu, Xuan He, Qifa Yan, Xiaohu Tang,
arXiv:2612.38332, nộp 23/12/2026, https://arxiv.org/abs/2612.38332).

> **Phạm vi trung thực:** lab chỉ đọc abstract. Abstract khẳng định:
> torus `m×m` chẵn `m≥4`, thể tích tối thiểu `2(m²−1)M` byte-hop, tối
> đa `2m−1` vòng, cực tiểu hoá tổng tải đỉnh link có hướng theo vòng;
> số chunk tối thiểu cho cân bằng hoàn hảo là `2m²` kể cả chunk biến
> thiên; lịch staged `2mt` chunk bằng nhau đạt tối đa `1+1/t` lần cận
> trung bình; chứng nhận tối ưu 810/1.392 trường hợp; torus `8×8`
> dung sai 10% giảm ngân sách chunk bằng nhau từ 128 xuống 32. Lab
> **không** tái lập các chứng minh/chứng nhận đó (dual-root forest,
> mirroring, tách root edge bằng tự đẳng cấu). Nó tự hình thức hoá
> một họ lịch cây/rừng phân số tường minh và đo chính xác các cơ chế
> xung quanh: đối xứng root, thứ tự chiều, chia phân số cho cha
> ngắn nhất, so le thời gian, overhead header, hỏng link. Khác biệt
> giả định quan trọng: lab cho phép một chunk **chia phân số** cho
> nhiều cha (mỗi phần là một sub-chunk), dùng `2m` vòng thay vì
> `2m−1`, và root đặt trải đều — nên số chunk "hoàn hảo" ở đây không
> so trực tiếp được với `2m²` của paper.

## Mô hình

- Torus `m×m`, `N=m²` nút, `4N` link có hướng. `K` chunk, mỗi chunk
  cỡ `1/K` (`M=1`) và một root; chunk được reduce về root dọc đường
  ngắn nhất rồi broadcast ngược lại. Nút cách root `d` gửi partial ở
  vòng reduce `D−d`, nhận kết quả ở vòng `D+d−1` (`D` = đường kính).
- Thể tích luôn đúng `2(N−1)` byte-hop mọi chính sách. Mục tiêu: tổng
  theo vòng của tải đỉnh link có hướng; cận trung bình
  `2(N−1)/(4N) = (N−1)/(2N)`. Tỉ lệ = mục tiêu / cận trung bình.
- Chính sách: `xy`/`yx` (thứ tự chiều, tie antipode đi hướng +),
  `mixed` (luân phiên XY/YX theo chunk), `frac_xy_yx` (mỗi chunk
  chia nửa XY nửa YX), `hfirst` (3/4 phần chia cho cha ngang),
  `equal_parent` (chia đều cho mọi cha ngắn nhất — nút có 1–4 cha).
- Root: `spread` (stride đều), `clustered` (nửa hàng đầu), `same`,
  ngẫu nhiên có seed; census toàn bộ gán XY/YX (`m=4,K=16`, 65.536
  gán) và toàn bộ tập con root (`m=4,K=8`, 12.870 tập); so le vòng
  bắt đầu; overhead header mỗi chunk; hỏng link có hướng định tuyến
  lại theo BFS trên đồ thị còn lại.

## Phát hiện chính (exact)

- **Đối xứng, không phải số chunk, mới cho cân bằng hoàn hảo trong
  họ lịch này.** `equal_parent` với `K=N` (một chunk root tại mỗi
  nút) đạt tỉ lệ đúng **1,0000** ở mọi `m=4,6,8,10` — và cả torus lẻ
  `m=5,7`: root phủ đều + chia đều cho cha là bất biến tịnh tiến/quay
  nên mọi link có hướng chịu tải bằng nhau từng vòng. Tăng `K` lên
  `2N,4N` không đổi gì nữa.
- **Cây không chia bão hoà ở tỉ lệ ~2.** `xy` tại `K=N` cho mục tiêu
  đúng `1,0000` mọi `m` (tỉ lệ 2,1333/2,0571/2,0317/2,0202 tại
  `m=4/6/8/10`) và **không cải thiện** khi `K=2N` hay `4N`: chunk mịn
  hơn chỉ nhân bản cùng một hình tải. `mixed` XY/YX cứu một phần
  (1,3968 tại `m=8`), chia phân số nửa-nửa tốt hơn (1,1429), nhưng
  chỉ chia đều cho mọi cha mới chạm 1,0. Thứ tự ưu tiên cha lệch
  (`hfirst`) phá cân bằng: 1,3889 tại `m=8`, tệ hơn cả `frac_xy_yx`.
- **Ở `K` nhỏ, chunk mịn thắng lớn; gần `N` thì chững.** `m=8`,
  `equal_parent`: tỉ lệ 20,6561 → 12,6984 → 7,0265 → 3,5132 →
  1,7566 → 1,2169 → 1,0000 tại `K=1,2,4,8,16,32,64`. Nhưng dung sai
  chặt đòi gần đủ `N` chunk: `m=8` cần `K=59` cho eps=10%, `K=61`
  cho 5%, `K=64` cho hoàn hảo (root stride chưa phủ đều thì đối xứng
  chưa khép). Đây là phía ngược của kết quả paper (128→32 ở dung sai
  10% với chunk bằng nhau không chia, lịch staged) — hai mô hình khác
  giả định, đặt cạnh nhau để thấy giá của việc cấm chia phân số.
- **Vị trí root quan trọng hơn số chunk ở `K=N/2`.** `m=8,K=32`,
  `equal_parent`: spread tỉ lệ 1,2169; clustered đúng **2,0000** (mọi
  `m`); root ngẫu nhiên (seed 7) 3,1217 — tệ hơn clustered; cùng một
  root 20,6561. Census `m=4,K=8`: spread là tối ưu toàn cục
  (35/48≈0,7292, chỉ 36/12.870 tập con đạt), nhưng trung vị = cực đại
  = 0,9375: đa số tập root tệ như nhau, chỉ thiểu số có cấu trúc mới
  tốt.
- **Census gán XY/YX chỉ có 3 giá trị.** `m=4,K=16`: 65.536 gán cho
  đúng 3 mục tiêu {0,75 (16 gán), 0,875 (180 gán), 1,0 (65.340 gán)}.
  Luân phiên đều (`mixed`, 0,875) **không** tối ưu; 16 gán tối ưu
  0,75 có cấu trúc khối. Gán ngẫu nhiên gần như chắc chắn rơi vào
  1,0 — không gian lịch tốt rất mỏng.
- **So le thời gian hại mục tiêu tổng-đỉnh.** Dời vòng bắt đầu của
  chunk (stagger ≤1/2/4/8, `mixed,K=N,m=8`) làm mục tiêu tăng
  0,6875 → 0,8125 → 1,6875 → 1,5000 → 3,2188 và đỉnh vòng đơn cũng
  không giảm (0,0781 → 0,2031 ở stagger 8): thêm vòng là thêm số hạng
  đỉnh phải trả, trong khi tải dồn cục bộ không tan. "Earliest
  arrival" ở đây thắng staging ngây thơ — ngược với trực giác làm
  mượt, khớp hướng cảnh báo của abstract rằng ép earliest arrival
  *có thể* tăng tải tuỳ cấu trúc (ở đây staging mù mới là phía hại).
- **Overhead header đặt trần độ mịn hữu ích.** Chi phí
  `mục tiêu + K·h` (`m=8`): `h=0,001` tối ưu `K=64`; `h=0,005` tối ưu
  `K=32`; `h≥0,02` tối ưu `K=16`. Chunk hoàn hảo `K=64` chỉ đáng khi
  header rẻ hơn ~0,5% cỡ dữ liệu mỗi chunk.
- **Hỏng link: thể tích giữ nguyên, cân bằng vỡ.** `m=8,K=64`,
  `equal_parent`: hỏng 1 link có hướng tỉ lệ 1,4392; hỏng ngẫu nhiên
  10% link 2,1587; cắt cột 8 link 2,4656 và vòng tăng 16→22. Định
  tuyến lại đường ngắn nhất giữ đúng `2(N−1)` byte-hop trong cả ba ca
  — cái mất là đối xứng, không phải thể tích.
- **Torus lẻ không cần chunk đặc biệt trong mô hình này.** `m=5,7`
  cũng đạt tỉ lệ 1,0 tại `K=N`; khác biệt cấu trúc duy nhất: nút lẻ
  có tối đa 2 cha (không antipode), nút chẵn có tới 4 cha (điểm đối
  cực có 4 cha, các nút trên trục đối cực có 3). Điều kiện `m` chẵn
  của paper gắn với ràng buộc vòng `2m−1` và chunk không chia, không
  phải với cân bằng tải tự thân.

## Chạy

```bash
python3 -m unittest discover -s tests -v   # 12 test
python3 benchmarks/benchmark.py            # 10 bảng exact, ~80 giây
```

## English summary

Exact `Fraction` simulation of chunk granularity and link-load
balance for AllReduce on even square tori, inspired by
arXiv:2612.38332 (abstract only; the paper's optimality certificates
are not reproduced). In this self-formalised family — fractional
splitting among shortest-path parents allowed, `2m` rounds, spread
roots — perfect balance (ratio exactly 1.0 to the averaging bound)
comes from symmetry at `K=N` chunks, not from finer chunking: unsplit
XY trees saturate near ratio 2.0 for any `K≥N`, mixed XY/YX reaches
1.397 and half/half fractional splitting 1.143 at `m=8`. Root
placement dominates at `K=N/2` (spread 1.217, clustered exactly 2.0,
random 3.122, single root 20.656); a census of all 65,536 XY/YX
assignments at `m=4` yields only three objective values with 16
optimal structured assignments beating plain alternation; staggering
chunk starts hurts the sum-of-peaks objective; per-chunk header
overhead caps useful granularity; link failures preserve volume but
break balance (one link: ratio 1.439, column cut: 2.466).
