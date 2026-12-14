// Multiscale, two-sided temporal filtering. All output images are real rendered
// frames. No temporal operation crosses a cut. The two directions independently
// estimate movement.
struct Flow {
  float x, y, q;
};
template <class F> void rows(int n, F fn) {
#ifdef __APPLE__
  dispatch_apply_f(n, dispatch_get_global_queue(QOS_CLASS_UTILITY, 0), &fn,
                   [](void *f, size_t y) { (*static_cast<F *>(f))(int(y)); });
#else
  for (int y = 0; y < n; ++y)
    fn(y);
#endif
}
struct Level {
  int w, h;
  img p;
  Level(int width, int height) : w(width), h(height), p(w * h) {}
  explicit Level(const img &im) : Level(W, H) {
    rows(h, [&](int i) {
      auto q = im.data() + i * w * 3;
      for (int j = 0; j < w; j++, q += 3)
        p[i * w + j] = (q[0] * 54 + q[1] * 183 + q[2] * 19 + 128) >> 8;
    });
  }
  Level half() const {
    Level key(w / 2, h / 2);
    rows(key.h, [&](int i) {
      const auto a = p.data() + 2 * i * w, b = a + w;
      for (int j = 0; j < key.w; j++) {
        int c = 2 * j;
        key.p[i * key.w + j] =
            byte_t((a[c] + a[c + 1] + b[c] + b[c + 1] + 2) / 4);
      }
    });
    return key;
  }
};
struct Pyramid {
  Level l0, l1, l2, l3;
  explicit Pyramid(const img &im)
      : l0(im), l1(l0.half()), l2(l1.half()), l3(l2.half()) {}
};
struct Field {
  int nx, ny, step;
  vector<Flow> b;
  Field(int w, int h, int st)
      : nx((w + st - 1) / st), ny((h + st - 1) / st), step(st), b(nx * ny) {}
  const Flow &get(int i, int j) const {
    return b[clamp(i, 0, ny - 1) * nx + clamp(j, 0, nx - 1)];
  }
};
// Solve a small local translation. Test an alternate prediction at occlusion
// boundaries.
template <int S, int R, int K, int Range, bool sub>
Field search(const Level &A, const Level &B, const Field *parent = nullptr) {
  int w = A.w, h = A.h;
  Field out(w, h, S);
  constexpr int side = 2 * R / K + 1, area = side * side;
  rows(out.ny, [&](int i) {
    for (int j = 0; j < out.nx; j++) {
      int x = clamp(j * S + S / 2, R, w - R - 1),
          y = clamp(i * S + S / 2, R, h - R - 1);
      auto a = A.p.data() + y * w + x, b = B.p.data() + y * w + x;
      auto dist = [&](int u, int v) {
        if (x + u < R || x + u >= w - R || y + v < R || y + v >= h - R)
          return 1e7f;
        auto d = b + v * w + u;
        int e = 0;
        for (int yy = -R; yy <= R; yy += K) {
          auto z = a + yy * w, t = d + yy * w;
          for (int xx = -R; xx <= R; xx += K)
            e += min(abs(int(z[xx]) - t[xx]), 54);
        }
        return float(e) + (sub ? .067f : .43f) * (abs(u) + abs(v));
      };
      float best = 1e8f;
      int u = 0, v = 0;
      auto check = [&](int xx, int yy) {
        float a = dist(xx, yy);
        if (a < best) {
          u = xx;
          v = yy;
          best = a;
        }
      };
      check(0, 0);
      if (parent) {
        int I = y / (2 * parent->step), J = x / (2 * parent->step);
        auto pred = parent->get(I, J);
        check(2 * int(pred.x), 2 * int(pred.y));
        if (best > 3.9f * area) {
          for (int yy = -1; yy <= 1; yy++)
            for (int xx = -1; xx <= 1; xx++) {
              if (!xx && !yy)
                continue;
              auto q = parent->get(I + yy, J + xx);
              int m = 2 * int(q.x), n = 2 * int(q.y);
              if (m != u || n != v)
                check(m, n);
            }
        }
      }
      int U = u, V = v;
      if (best > .15f * area)
        for (int yy = V - Range; yy <= V + Range; yy++)
          for (int xx = U - Range; xx <= U + Range; xx++)
            check(xx, yy);
      float dx = u, dy = v;
      if constexpr (sub) {
        auto offset = [&](float a, float b) {
          if (max(a, b) > 1e6f)
            return 0.f;
          return clamp(.5f * (a - b) / max(.1f, a + b - 2 * best), -.5f, .5f);
        };
        dx += offset(dist(u - 1, v), dist(u + 1, v));
        dy += offset(dist(u, v - 1), dist(u, v + 1));
      }
      out.b[i * out.nx + j] = {dx, dy,
                               1.f - smooth((best / float(area) - 5.f) / 17.f)};
    }
  });
  return out;
}
Field match(const Pyramid &A, const Pyramid &B) {
  auto coarse = search<8, 4, 1, 8, false>(A.l3, B.l3);
  auto mid = search<8, 5, 1, 2, false>(A.l2, B.l2, &coarse);
  auto fine = search<8, 5, 1, 2, false>(A.l1, B.l1, &mid);
  return search<16, 10, 2, 2, true>(A.l0, B.l0, &fine);
}
// Interpolate neighbouring vectors only where the motion belongs to the same
// surface.
static inline Flow estimate(const Field &F, int x, int y) {
  int j = x / 16, i = y / 16;
  float dx = (x % 16 - 7.5f) / 16.f, dy = (y % 16 - 7.5f) / 16.f;
  int j1 = j + (dx < 0 ? -1 : 1), i1 = i + (dy < 0 ? -1 : 1);
  dx = fabsf(dx);
  dy = fabsf(dy);
  const auto ref = F.b[i * F.nx + j];
  float ww = (1 - dx) * (1 - dy);
  float u = ww * ref.x, v = ww * ref.y, q = ww * ref.q;
  auto add = [&](const Flow &f, float w) {
    float len = fabsf(f.x - ref.x) + fabsf(f.y - ref.y);
    w *= clamp1(1.24f - len * .49f);
    u += w * f.x;
    v += w * f.y;
    q += w * f.q;
    ww += w;
  };
  add(F.get(i, j1), dx * (1 - dy));
  add(F.get(i1, j), dy * (1 - dx));
  add(F.get(i1, j1), dx * dy);
  return {u / ww, v / ww, q / ww};
}
img soften(const img &im) {
  img tmp(im.size()), out(im.size());
  rows(H, [&](int y) {
    int k = y * W * 3;
    for (int i = 0; i < W * 3; i++, k++)
      tmp[k] = (im[k] * 192 + im[k - (i > 2 ? 3 : 0)] * 32 +
                im[k + (i < W * 3 - 3 ? 3 : 0)] * 32 + 128) >>
               8;
  });
  rows(H, [&](int y) {
    auto p = tmp.data() + y * W * 3, q = p - (y > 0 ? 3 * W : 0),
         r = p + (y + 1 < H ? 3 * W : 0), o = out.data() + y * W * 3;
    for (int j = 0; j < W * 3; j++)
      o[j] = (p[j] * 192 + (q[j] + r[j]) * 32 + 128) >> 8;
  });
  return out;
}
img optical(const img &im, const img &last, const img &after) {
  if (last.empty() || after.empty())
    return soften(im);
  Pyramid core(im);
  auto F = match(core, Pyramid(last)), G = match(core, Pyramid(after));
  img out(im.size());
  rows(H, [&](int i) {
    for (int j = 0; j < W; j++) {
      int k = (i * W + j) * 3;
      auto f = estimate(F, j, i), g = estimate(G, j, i);
      auto sample = [&](const img &fr, float x, float y, float *v) {
        float u = j + x, t = i + y;
        if (u < 0 || t < 0 || u >= W - 1 || t >= H - 1) {
          for (int c = 0; c < 3; c++)
            v[c] = im[k + c];
          return;
        }
        int a = int(u), b = int(t);
        u -= a;
        t -= b;
        auto p = fr.data() + 3 * (b * W + a);
        for (int c = 0; c < 3; c++, p++)
          v[c] = (1 - t) * (p[0] + u * (p[3] - p[0])) +
                 t * (p[3 * W] + u * (p[3 * W + 3] - p[3 * W]));
      };
      float a[3], b[3], l[3], r[3];
      sample(last, f.x, f.y, a);
      sample(after, g.x, g.y, b);
      float vx = (g.x - f.x) * .075f, vy = (g.y - f.y) * .075f;
      float accel = fabsf(g.x + f.x) + fabsf(g.y + f.y);
      float consistent = 1.f - smooth((accel - 1.35f) / 4.2f);
      float shutter = .043f * consistent * min(f.q, g.q);
      sample(im, -vx, -vy, l);
      sample(im, vx, vy, r);
      float factor = .277f * (.38f + .62f * consistent);
      for (int c = 0; c < 3; c++) {
        float center = im[k + c], a0 = a[c] - center, a1 = b[c] - center;
        float w0 = f.q / (1.f + a0 * a0 * .00112f),
              w1 = g.q / (1.f + a1 * a1 * .00112f);
        float val = center + factor * (w0 * a0 + w1 * a1) +
                    shutter * (l[c] + r[c] - 2 * center);
        out[k + c] = byte_t(clamp(val + .5f, 0.f, 255.f));
      }
    }
  });
  return soften(out);
}
