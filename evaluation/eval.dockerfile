# ChessCoach 평가 환경이에요. 클라우드 전용 구성은 넣지 않아요.
# Ubuntu 20.04에 TensorFlow 2.5.0이 요구하는 CUDA 11.2와 cuDNN 8이 들어 있는 이미지예요.
FROM nvidia/cuda:11.2.2-cudnn8-runtime-ubuntu20.04@sha256:56490afc95be92b7e831833eb91668294e18a7c785fdb7af0f03eb7d26aedd52 AS tensorflow

RUN apt-get update && \
  apt-get install -y --no-install-recommends python3-pip && \
  rm -rf /var/lib/apt/lists/*

COPY evaluation/requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir pip==24.0 && \
  pip3 install --no-cache-dir -r /tmp/requirements.txt

ENV PYTHONUNBUFFERED=1
WORKDIR /evaluation

# 엔진과 평가 도구를 빌드하는 단계예요. 패키지 목록은 setup.sh를 따르고, google-cloud-sdk는 넣지 않아요.
FROM tensorflow AS engine

RUN apt-get update && \
  apt-get install -y --no-install-recommends \
    meson g++ make pkg-config python3-dev libgtest-dev zlib1g-dev curl ca-certificates

# meson.build가 protobuf 3.13.0 정적 라이브러리를 요구해요.
RUN mkdir /opt/protobuf-src && \
  curl -fsSL https://github.com/protocolbuffers/protobuf/releases/download/v3.13.0/protobuf-cpp-3.13.0.tar.gz | tar -xz -C /opt/protobuf-src && \
  cd /opt/protobuf-src/protobuf-3.13.0 && \
  ./configure && \
  make -j"$(nproc)" && \
  make install && \
  ldconfig

COPY . /chesscoach
WORKDIR /chesscoach
# Windows에서 받은 소스는 줄 끝이 CRLF라서, 셸 스크립트와 데이터 파일이 읽히도록 LF로 바꿔요.
RUN grep -rIl "$(printf '\r')" . | xargs -r sed -i 's/\r$//'
# cloud_data_root를 비워서 Google Cloud Storage에 접속을 시도하지 않게 해요.
RUN sed -i 's|^cloud_data_root = .*|cloud_data_root = ""|' config.toml && \
  grep -q '^cloud_data_root = ""$' config.toml
# 가중치를 못 읽었을 때 균일 예측으로 조용히 넘어가지 않고 실패하게 해요.
RUN sed -i 's|^allow_uniform = true$|allow_uniform = false|' config.toml && \
  ! grep -q '^allow_uniform = true' config.toml
# 이 PC에서 속도를 재서 정한 탐색 설정이에요(speed.md). 모든 평가에 똑같이 써요.
RUN sed -i -e 's|^search_threads = 8$|search_threads = 2|' \
    -e 's|^search_parallelism = 256$|search_parallelism = 256|' \
    -e 's|^Hash = 8192 |Hash = 4096 |' config.toml && \
  grep -q '^search_threads = 2$' config.toml && \
  grep -q '^search_parallelism = 256$' config.toml && \
  grep -q '^Hash = 4096 ' config.toml
RUN bash build.sh release install
# 대국 도구 cutechess-cli가 Qt를 써요.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libqt5core5a

WORKDIR /evaluation
