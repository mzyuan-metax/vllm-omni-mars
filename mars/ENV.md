# ENV —— 离线真机环境快照

> 真卡机环境口径（编译复现对照用）。**不含内网 IP / 凭据 / SSH 密码**（红线）。
> 约束与踩坑见根 `AGENTS.md`；逐项过程见 `docs/KNOWN-ISSUES.md`。

## 硬件

| 项 | 值 |
|---|---|
| GPU | Mars GPU ×2（64 GiB HBM2e / 卡） |
| 主机内存 | ≥ 384 GiB（层式 offload pinned 缓冲） |

## 软件栈

| 组件 | 版本 / 口径 |
|---|---|
| HTHPCC SDK | 3.10.2.6（`/opt/hpcc`） |
| 驱动 | 真机已装（`/opt/htdriver` 约定） |
| torch | 2.13.0+mars3.10.2.6 |
| vllm / vllm_mars | 0.35.0（时代匹配 host，独立 venv） |
| vllm_omni | 0.35.0rc1 |
| vllm_omni_mars | 0.35.0（本仓库 wheel） |
| hcoplib | 0.4.17 |
| transformers | 5.16.1 ≤ x < 5.26.0 |
| Python | 3.12（venv：`omni035-venv` 约定） |

## 环境变量（服务/编译常用）

```bash
export HPCC_PATH=/opt/hpcc
export HTCC_TOOLCHAIN_PROGRAM_TIMEOUT=3
export CUDA_VISIBLE_DEVICES=<分配>
export VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_OMNI_VIDEO_SYNC_TIMEOUT=7200
export HF_HUB_OFFLINE=1
export USE_HUB_KERNELS=NO
# ffmpeg 依赖 libxcb-shm/shape/xfixes（镜像裁掉）：
export LD_LIBRARY_PATH=<xcb-libs 目录>:/opt/hpcc/ffmpeg/lib:/opt/hpcc/ffmpeg/thirdparty/lib:$LD_LIBRARY_PATH
```

## 依赖来源

- 离线 wheelhouse：真机预置 wheel 目录（`pip install --no-index --find-links <wheelhouse>`）。
- 依赖单一事实源：`mars/requirements.txt`；安装脚本 `mars/scripts/install_deps.sh`（离线感知）。

## 部署 YAML 显存标定注意

vllm-omni 自带 deploy YAML 的 `gpu_memory_utilization` 按参考卡（140 GB 级）标定；
64 GiB 卡需按实际权重/ KV 重标定（例：MiniMax-Music3 stage-1 gmu 0.2 ≈ 12.8 GiB
容不下 ≈19.6 GiB 权重 → 用 `minimax_music3_2gpu.yaml` 0.85/0.6）。
