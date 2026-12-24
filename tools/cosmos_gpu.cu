#include <cuda_runtime.h>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

#define N (1 << 22)
#define THREADS 256

__global__ void mul_kernel(const float *a, const float *b, float *c) {
  int i = blockIdx.x * blockDim.x + threadIdx.x;
  if (i < N) c[i] = a[i] * b[i] + 1.0f;
}

int main(int argc, char **argv) {
  int frames = argc > 1 ? atoi(argv[1]) : 1500;
  float *da, *db, *dc;
  cudaMalloc(&da, N * sizeof(float));
  cudaMalloc(&db, N * sizeof(float));
  cudaMalloc(&dc, N * sizeof(float));
  std::vector<float> host(N, 1.0f);
  std::vector<float> out(N, 0.0f);
  cudaMemcpy(db, host.data(), N * sizeof(float), cudaMemcpyHostToDevice);
  int blocks = (N + THREADS - 1) / THREADS;
  for (int f = 0; f < frames; ++f) {
    auto s = std::chrono::steady_clock::now();
    for (int i = 0; i < N; ++i) host[i] = 1.0f + (i & 7) * 0.01f;
    cudaMemcpy(da, host.data(), N * sizeof(float), cudaMemcpyHostToDevice);
    mul_kernel<<<blocks, THREADS>>>(da, db, dc);
    cudaMemcpy(out.data(), dc, N * sizeof(float), cudaMemcpyDeviceToHost);
    cudaDeviceSynchronize();
    auto e = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(e - s).count();
    std::printf("%.4f\n", ms);
  }
  double sum = 0.0;
  for (int i = 0; i < N; ++i) sum += out[i];
  std::fprintf(stderr, "checksum=%.1f\n", sum);
  cudaFree(da);
  cudaFree(db);
  cudaFree(dc);
  return 0;
}
