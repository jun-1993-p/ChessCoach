# ChessCoach 평가 환경이에요. 클라우드 전용 구성은 넣지 않아요.
# Ubuntu 20.04에 TensorFlow 2.5.0이 요구하는 CUDA 11.2와 cuDNN 8이 들어 있는 이미지예요.
FROM nvidia/cuda:11.2.2-cudnn8-runtime-ubuntu20.04@sha256:56490afc95be92b7e831833eb91668294e18a7c785fdb7af0f03eb7d26aedd52

RUN apt-get update && \
  apt-get install -y --no-install-recommends python3-pip && \
  rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir pip==24.0 && \
  pip3 install --no-cache-dir -r /tmp/requirements.txt

ENV PYTHONUNBUFFERED=1
WORKDIR /evaluation
