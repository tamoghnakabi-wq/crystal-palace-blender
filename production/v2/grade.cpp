#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <turbojpeg.h>
#include <vector>
#if defined(__APPLE__)
#include <dispatch/dispatch.h>
#endif
using namespace std;
using byte_t = unsigned char;
using floats = vector<float>;
using img = vector<byte_t>;
int W, H, w, h;
static inline float clamp1(float x) { return min(1.f, max(0.f, x)); }
static inline float smooth(float x) {
  x = clamp1(x);
  return x * x * (3 - 2 * x);
}
static inline float luma(const byte_t *a) {
  return (.225f * a[0] + .675f * a[1] + .1f * a[2]) * (1 / 255.f);
}
float at(const floats &a, float x, float y) {
  x = min(float(w - 1.0001), max(0.f, x));
  y = min(float(h - 1.0001), max(0.f, y));
  int ix = (int)x, iy = (int)y;
  float u = x - ix, v = y - iy;
  auto p = a.data() + iy * w + ix;
  return (p[0] * (1 - u) + p[1] * u) * (1 - v) +
         (p[w] * (1 - u) + p[w + 1] * u) * v;
}
floats blur(floats a, int r) {
  floats b(w * h);
  float iw = 1.f / (2 * r + 1);
  for (int k = 0; k < 3; k++) {
    for (int i = 0; i < h; i++) {
      float s = 0;
      auto p = a.data() + i * w;
      for (int j = -r; j <= r; j++)
        s += p[max(j, 0)];
      for (int j = 0; j < w; j++) {
        b[i * w + j] = s * iw;
        s += p[min(w - 1, j + r + 1)] - p[max(0, j - r)];
      }
    }
    for (int j = 0; j < w; j++) {
      float s = 0;
      auto p = b.data() + j;
      for (int i = -r; i <= r; i++)
        s += p[w * max(i, 0)];
      for (int i = 0; i < h; i++) {
        a[i * w + j] = s * iw;
        s += p[w * min(h - 1, i + r + 1)] - p[w * max(0, i - r)];
      }
    }
  }
  return a;
}
img read(string file) {
  FILE *f = fopen(file.c_str(), "rb");
  if (!f) {
    fprintf(stderr, "Missing %s\n", file.c_str());
    exit(1);
  }
  fseek(f, 0, SEEK_END);
  size_t size = ftell(f);
  rewind(f);
  img data(size);
  fread(data.data(), 1, size, f);
  fclose(f);
  auto td = tjInitDecompress();
  int sub, space;
  if (tjDecompressHeader3(td, data.data(), size, &W, &H, &sub, &space))
    exit(2);
  img im(W * H * 3);
  if (tjDecompress2(td, data.data(), size, im.data(), W, 0, H, TJPF_RGB,
                    TJFLAG_FASTDCT))
    exit(3);
  tjDestroy(td);
  return im;
}
void save(string file, const img &im) {
  tjhandle td = tjInitCompress();
  unsigned char *o = nullptr;
  unsigned long n = 0;
  tjCompress2(td, im.data(), W, 0, H, TJPF_RGB, &o, &n, TJSAMP_444, 96,
              TJFLAG_ACCURATEDCT);
  FILE *f = fopen(file.c_str(), "wb");
  fwrite(o, 1, n, f);
  fclose(f);
  tjFree(o);
  tjDestroy(td);
}
float curve(float x, int channel) {
  const float points[3][12] = {
      {.041, .059, .116, .200, .296, .431, .582, .733, .860, .933, .975, 1.0},
      {.049, .068, .129, .222, .326, .452, .586, .709, .808, .894, .959, .991},
      {.062, .082, .148, .236, .337, .456, .579, .685, .774, .869, .936, .979}};
  const float in[12] = {0,   .08, .16, .25, .34,  .44,
                        .54, .64, .74, .84, .936, 1};
  int j = 0;
  while (j < 10 && x > in[j + 1])
    j++;
  return points[channel][j] +
         (x - in[j]) * (points[channel][j + 1] - points[channel][j]) /
             (in[j + 1] - in[j]);
}
int cuts[] = {1, 193, 385, 553, 709, 877, 1033, 1201, 1441};
int shot(int f) {
  int z = 0;
  while (f >= cuts[z + 1])
    z++;
  return z;
}
img grade(const img &src, int frame) {
  int s = shot(frame);
  float a = (frame - cuts[s]) / float(cuts[s + 1] - cuts[s]);
  bool garden = s == 0 || s == 7;
  int dec = W / 320;
  w = W / dec;
  h = H / dec;
  floats high(w * h), avg(w * h);
  for (int i = 0; i < h; i++)
    for (int j = 0; j < w; j++) {
      float g = 0, m = 0;
      for (int y = i * dec; y < (i + 1) * dec; y++)
        for (int x = j * dec; x < (j + 1) * dec; x++) {
          float l = luma(src.data() + 3 * (y * W + x));
          g += smooth((l - .69f) / .29f);
          m += l;
        }
      high[i * w + j] = g / (dec * dec);
      avg[i * w + j] = m / (dec * dec);
    }
  auto b1 = blur(high, 2), b2 = blur(high, 12), b3 = blur(high, 32),
       local = blur(avg, 10);
  floats rays(w * h);
  float sx[] = {.958f + .015f * a, .117f,           .430f, .32f,
                .732f - .087f * a, .79f - .22f * a, .307f, 1.013f - .475f * a};
  float sy[] = {
      .28f + .022f * a, .27f,           .361f, .31f, .39f, .55f - .05f * a,
      .397f - .05f * a, .31f - .05f * a};
  float sourceX = sx[s], sourceY = sy[s];
  for (int i = 0; i < h; i++)
    for (int j = 0; j < w; j++) {
      float r = 0;
      for (int k = 0; k < 48; k++) {
        float u = 1.f - k * .0165f, xx = j * u + w * sourceX * (1 - u),
              yy = i * u + h * sourceY * (1 - u);
        r += at(high, xx, yy) * (.4f + u);
      }
      rays[i * w + j] = r / 48;
    }
  auto haze = blur(rays, 1);
  static float table[3][2049];
  for (int j = 0; j <= 2048; j++)
    for (int k = 0; k < 3; k++)
      table[k][j] = curve(j / 2048.f, k);
  img out(src.size());
  const float fade =
      smooth((1440 - frame) / 38.f) * (.2f + .8f * smooth((frame + 2) / 17.f));
  const float expos[] = {.955, .998, .968, 1.044, .958, 1.029, .961, .963};
  auto calc = [&](size_t iy) {
    int i = (int)iy;
    uint32_t seed = 1954157u * (i + 1) + uint32_t(frame) * 32145u;
    for (int j = 0; j < W; j++) {
      float x = (j + .5f) / float(W), y = (i + .5f) / float(H);
      int pos = 3 * (i * W + j);
      const auto p = src.data() + pos;
      float l = luma(p), dx = x - .5f, dy = y - .5f, d2 = dx * dx + dy * dy;
      float u = x * w - .5f, v = y * h - .5f;
      float localC = at(local, u, v), bloom1 = at(b1, u, v),
            bloom2 = at(b2, u, v), bloom3 = at(b3, u, v);
      float vig = (1 - .34f * d2 - .53f * d2 * d2);
      float illum = expos[s] * vig;
      float d = (x - sourceX) * (x - sourceX) +
                .3164f * (y - sourceY) * (y - sourceY);
      float glow = .080f * bloom1 + .061f * bloom2 + .055f * bloom3 +
                   .123f * at(haze, u, v);
      if (s == 0)
        glow += .132f / (1 + 13.f * d);
      else if (s == 7)
        glow += .177f / (1 + 94.f * d);
      else if (s == 2)
        glow += .151f / (1 + 39.f * d);
      else if (s == 1 || s == 3 || s == 4)
        glow += .115f / (1 + 24.f * d);
      else if (s == 5)
        glow += .088f / (1 + 50.f * d);
      else if (s == 6)
        glow += .186f / (1 + 65.f * d);
      float warm = smooth((l - .30f) * 2.5f), noise = 0.f;
      seed = 1664525u * seed + 1013904223u;
      noise += float(seed >> 16) / 65536;
      seed = 1664525u * seed + 1013904223u;
      noise += float(seed >> 16) / 65536;
      noise = (noise - 1.f) * .011f;
      float color =
          s == 7 ? 1.073f
                 : (s == 0 ? .83f : (s == 5 || s == 2 ? 1.002f : 1.078f));
      for (int k = 0; k < 3; k++) {
        float ch = (l + (p[k] / 255.f - l) * color);
        float acutance = (l - localC) * .047f;
        float darks = (garden ? .031f : .006f) * (1 - smooth((l - .4f) * 2.6f));
        float base = (ch + acutance - darks) * illum;
        // A soft graduated filter tempers bright sky over the roofs.
        if (s == 1 || s == 6)
          base *= 1.f - (s == 1 ? .195f : .078f) * smooth((.517f - y) * 2.71f);
        if (s == 7) {
          float sky = 1.f - smooth((y - .315f) / .22f);
          float dusk = sky * smooth((l - .46f) * 3.5f);
          base += dusk * (k == 0 ? .031f : k == 1 ? .002f : -.007f);
          base -= (k == 0 ? .043f : k == 1 ? .032f : .011f) * (1.f - sky);
          base *= 1.f - .083f * smooth((.28f - y) * 4.34f);
        }
        if (s == 0) {
          base += .015f * (k == 0 ? .41f : k == 1 ? -.25f : .44f);
          base += warm * (k == 0 ? .023f : k == 1 ? .004f : -.002f);
        }
        if (s == 4) {
          float cool = smooth((y - .56f) * 2.91f) * (1.f - warm);
          base += cool * (k == 0 ? -.037f : k == 1 ? .002f : -.003f);
          base += warm * (k == 0 ? .012f : k == 1 ? .001f : -.019f);
        }
        if (!garden) {
          float midtone = smooth(l * 6.f) * (1.f - smooth((l - .29f) * 2.f));
          base -= midtone * (s == 4 ? .047f
                                    : (s == 1 || s == 6
                                           ? .023f
                                           : (s == 2 || s == 5 ? .006f : 0.f)));
          base += midtone * (k == 0 ? -.007f : k == 1 ? .002f : .004f);
          base += warm * (k == 0 ? .009f : k == 1 ? .002f : -.004f);
          if (s == 5)
            base += .008f * (1.f - warm);
        }
        if (s == 1 || s == 2 || s == 3 || s == 6) {
          float veil = (1.f - smooth((l - .2f) * 2.5f)) * (1 - .35f * y);
          base += .018f * veil;
        }
        float soft = (k == 0 ? 1.112f : k == 1 ? .697f : .368f);
        base += glow * soft * (1 - .86f * base);
        base = clamp1(base);
        float t = base * 2048;
        int lo = min(int(t), 2047);
        float g = table[k][lo] + (table[k][lo + 1] - table[k][lo]) * (t - lo);
        out[pos + k] = byte_t(255 * clamp1((g + noise) * fade) + .5f);
      }
    }
  };
#ifdef __APPLE__
  dispatch_apply_f(
      H, dispatch_get_global_queue(QOS_CLASS_UTILITY, 0), &calc,
      [](void *fn, size_t y) { (*static_cast<decltype(calc) *>(fn))(y); });
#else
  for (int y = 0; y < H; ++y)
    calc(y);
#endif
  return out;
}
#include "shutter.hpp"

int main(int argc, char **argv) {
  string folder = argv[1];
  int first = atoi(argv[2]), end = atoi(argv[3]);
  bool still = argc > 4;
  img prev;
  auto get = [&](int frame) {
    char file[256];
    snprintf(file, 256, "%s/shot%04d.jpg", folder.c_str(), frame);
    return read(file);
  };
  img current = get(first), next;
  for (int i = first; i <= end; i++) {
    char filename[256];
    if (i < end)
      next = get(i + 1);
    else
      next.clear();
    img clean = ((i > first && i < end && shot(i) == shot(i - 1) &&
                  shot(i) == shot(i + 1))
                     ? optical(current, prev, next)
                     : soften(current));
    img out = grade(clean, i);
    prev = std::move(current);
    current = std::move(next);
    if (still) {
      snprintf(filename, 256, "look%04d.jpg", i);
      save(filename, out);
    } else if (fwrite(out.data(), 1, out.size(), stdout) != out.size())
      return 1;
    if (i % 48 == 0)
      fprintf(stderr, "Processed %d\n", i);
  }
}
