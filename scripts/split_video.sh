#!/usr/bin/env bash
# split_video.sh — 将视频按指定时长切割为多段
# 用法: bash split_video.sh --input <视频文件> [--segment 180] [--output-dir <目录>]
set -euo pipefail

SEGMENT_TIME=180          # 每段时长（秒），默认3分钟
INPUT=""
OUTPUT_DIR=""

usage() {
    echo "用法: $0 --input <视频文件> [--segment 180] [--output-dir <目录>]"
    echo "  --input       输入视频文件路径"
    echo "  --segment     每段时长(秒)，默认180（3分钟）"
    echo "  --output-dir  输出目录，默认与输入文件同目录"
    exit 1
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --input) INPUT="$2"; shift 2 ;;
        --segment) SEGMENT_TIME="$2"; shift 2 ;;
        --output-dir) OUTPUT_DIR="$2"; shift 2 ;;
        -h|--help) usage ;;
        *) echo "未知参数: $1"; usage ;;
    esac
done

# === 参数校验 ===
if [[ -z "$INPUT" ]]; then
    echo "[错误] 必须指定 --input"
    usage
fi

if [[ ! -f "$INPUT" ]]; then
    echo "[错误] 文件不存在: $INPUT"
    exit 1
fi

if ! [[ "$SEGMENT_TIME" =~ ^[0-9]+$ ]] || [[ "$SEGMENT_TIME" -lt 1 ]]; then
    echo "[错误] --segment 必须是正整数"
    exit 1
fi

# === 依赖检查 ===
for cmd in ffmpeg ffprobe; do
    if ! command -v "$cmd" &>/dev/null; then
        echo "[错误] 未找到 $cmd，请安装 ffmpeg"
        exit 1
    fi
done

# === 提取文件信息 ===
INPUT_DIR="$(dirname "$(realpath "$INPUT")")"
INPUT_NAME="$(basename "$INPUT")"
NAME_NO_EXT="${INPUT_NAME%.*}"
EXT="${INPUT_NAME##*.}"
OUTPUT_DIR="${OUTPUT_DIR:-$INPUT_DIR}"

mkdir -p "$OUTPUT_DIR"

# === 获取视频时长 ===
DURATION=$(ffprobe -v error -show_entries format=duration \
    -of csv=p=0 "$INPUT" 2>/dev/null | cut -d. -f1)

if [[ -z "$DURATION" ]] || [[ "$DURATION" -eq 0 ]]; then
    echo "[错误] 无法获取视频时长: $INPUT"
    exit 1
fi

DURATION_MIN=$((DURATION / 60))
DURATION_SEC=$((DURATION % 60))
echo "[信息] 视频: $INPUT_NAME"
echo "[信息] 时长: ${DURATION_MIN}分${DURATION_SEC}秒 (${DURATION}s)"

# === 判断是否需要切割 ===
if [[ "$DURATION" -le "$SEGMENT_TIME" ]]; then
    echo "[信息] 视频时长 ≤ ${SEGMENT_TIME}秒，无需切割"
    # 直接复制到输出目录
    cp "$INPUT" "$OUTPUT_DIR/${NAME_NO_EXT}_01.${EXT}"
    echo "[完成] 输出: $OUTPUT_DIR/${NAME_NO_EXT}_01.${EXT}"
    exit 0
fi

echo "[信息] 按 ${SEGMENT_TIME}秒/段 切割..."

# === ffmpeg segment 切割 ===
# 使用 segment muxer，在关键帧处切割，每段重置时间戳
# 输出格式: 原视频名_01.ext, 原视频名_02.ext, ...
ffmpeg -i "$INPUT" \
    -c copy \
    -map 0 \
    -f segment \
    -segment_time "$SEGMENT_TIME" \
    -segment_start_number 1 \
    -reset_timestamps 1 \
    -y \
    "$OUTPUT_DIR/${NAME_NO_EXT}_%02d.${EXT}" \
    2>&1 | tail -5

# === 结果报告 ===
if [[ $? -ne 0 ]]; then
    echo "[错误] ffmpeg 切割失败"
    exit 1
fi

SEGMENT_COUNT=$(ls -1 "$OUTPUT_DIR/${NAME_NO_EXT}"_*."${EXT}" 2>/dev/null | wc -l)
echo "[完成] 共输出 ${SEGMENT_COUNT} 个片段"
ls -lh "$OUTPUT_DIR/${NAME_NO_EXT}"_*."${EXT}"
