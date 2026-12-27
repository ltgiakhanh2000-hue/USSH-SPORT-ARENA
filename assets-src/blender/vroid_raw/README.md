# Thư mục thả file `.vrm` gốc từ VRoid Studio

Đặt các file `.vrm` xuất từ **VRoid Studio** (dùng preset mặc định của Pixiv để đảm bảo bản quyền thương mại & game) vào ngay thư mục này.

## Mẹo chỉnh tóc nhanh trong VRoid Studio (để chuyển sang PBR đẹp nhất)

1. Mở VRoid Studio → tạo mẫu **Nam** hoặc **Nữ** (dùng đầu mặc định cũng được, script Blender sẽ tự căn khớp sọ USSH).
2. Vào tab **Hairstyle**: tự chọn/trộn **Front Hair**, **Side Hair**, **Back Hair**, **Extensions** (đuôi ngựa / buộc hai bên / búi) cho tới khi ưng mắt.
3. Khuyến nghị nhanh:
   - Chỉnh **Thickness** ở mức **vừa – hơi dày** (tránh mỏng dính như giấy).
   - Ưu tiên kiểu **lọn đặc, mượt** (tránh kiểu phụ thuộc quá nhiều viền alpha mờ).
   - Với tóc nữ, **không dùng kiểu tomboy/pixie** theo chuẩn hiện tại của dự án.
   - Không cần chỉnh màu da, mắt, quần áo — script tự xóa thân/đầu VRoid và nhuộm lại `mat_hair` theo cấu hình.
4. Bấm **Export (góc trên phải) → Export as VRM** → điền Title / Creator → lưu file vào:
   - `assets-src/blender/vroid_raw/vroid_m01.vrm`
   - `assets-src/blender/vroid_raw/vroid_m02.vrm`
   - `assets-src/blender/vroid_raw/vroid_f01.vrm`
   - `assets-src/blender/vroid_raw/vroid_f02.vrm`
   *(hoặc tên bất kỳ, chỉ cần khai báo trong `../vroid_hair_pipeline/hair_presets.json` hoặc truyền `--vrm`)*

## Chạy tự động hóa Blender 5.3

```powershell
cd d:\USSH-Game\assets-src\blender\vroid_hair_pipeline
$b = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

# Kiểm tra nhanh 1 mẫu (~6-8 giây: front + 3/4)
& $b -b --python fit_vroid_hair.py -- --only hair_vroid_m01 --fast

# Nghiệm thu đầy đủ 5 góc + Round-Trip GLB + đồng bộ sang scenes/hairs & apps/web
& $b -b --python fit_vroid_hair.py -- --only hair_vroid_m01 --final
node compose_vroid_sheet.mjs
```
