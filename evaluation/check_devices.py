"""TensorFlow 버전과 장치를 출력하고, 연산이 실제로 어느 장치에서 도는지 확인해요.

TensorFlow 버전이 맞고 GPU나 CPU 중 하나에서 모든 연산이 되면 0으로, 아니면 1로 끝나요.
TensorFlow를 불러오지 못하면 예외와 함께 끝나요.
"""
import shutil
import subprocess
import sys
import traceback

import tensorflow as tf

EXPECTED_VERSION = "2.5.0"


def matmul():
    a = tf.random.uniform((256, 256))
    return tf.matmul(a, a)


def conv_channels_first():
    # py/model.py의 합성곱은 모두 channels_first(NCHW)라서 같은 형식으로 확인해요.
    images = tf.random.uniform((2, 16, 8, 8))
    filters = tf.random.uniform((3, 3, 16, 32))
    return tf.nn.conv2d(images, filters, strides=1, padding="SAME", data_format="NCHW")


def run_on(device, operation):
    name = f"{operation.__name__} on {device}"
    try:
        with tf.device(device):
            result = operation()
        result.numpy()
        if not result.device.endswith(device[1:]):
            raise RuntimeError(f"ran on {result.device}")
    except Exception:
        print(f"[FAIL] {name}")
        traceback.print_exc(file=sys.stdout)
        return False
    print(f"[ OK ] {name} -> {result.device}")
    return True


def main():
    # 다른 장치로 몰래 옮겨 실행하지 못하게 해요.
    tf.config.set_soft_device_placement(False)

    print("tensorflow", tf.__version__)
    print("python", sys.version.split()[0])
    build = tf.sysconfig.get_build_info()
    print("built for CUDA", build.get("cuda_version"), "cuDNN", build.get("cudnn_version"))
    # GPU 없이 띄운 컨테이너에는 nvidia-smi가 없어요.
    if shutil.which("nvidia-smi"):
        subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.free",
                        "--format=csv"], check=False)
    else:
        print("nvidia-smi: not found (container has no GPU access)")

    gpus = tf.config.list_physical_devices("GPU")
    for gpu in gpus:
        # 데스크톱과 GPU 메모리를 나눠 쓰므로 필요한 만큼만 잡아요.
        tf.config.experimental.set_memory_growth(gpu, True)
    print("devices:")
    for device in tf.config.list_physical_devices():
        details = tf.config.experimental.get_device_details(device)
        print(" ", device.name, device.device_type, details or "")

    operations = (matmul, conv_channels_first)
    gpu_ok = bool(gpus) and all([run_on("/device:GPU:0", op) for op in operations])
    cpu_matmul_ok, cpu_conv_ok = [run_on("/device:CPU:0", op) for op in operations]
    # 신경망에는 합성곱이 필요해서 행렬 곱만 되는 장치로는 추론할 수 없어요.
    cpu_ok = cpu_matmul_ok and cpu_conv_ok
    version_ok = tf.__version__ == EXPECTED_VERSION

    print()
    print("version matches:", version_ok)
    print("GPU usable:", gpu_ok)
    print("CPU matmul usable:", cpu_matmul_ok)
    print("CPU channels_first conv usable:", cpu_conv_ok)
    print("inference device:", "GPU" if gpu_ok else "CPU" if cpu_ok else "none")
    return 0 if version_ok and (gpu_ok or cpu_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
