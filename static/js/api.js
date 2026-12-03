// Lớp gọi API: mọi request đi qua đây, lỗi trả về dạng Error có .status
const API = {
  async request(method, path, body) {
    const opts = { method, headers: {}, credentials: 'same-origin' };
    if (body !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(path, opts);
    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!res.ok) {
      const err = new Error((data && data.error) || `Lỗi ${res.status}`);
      err.status = res.status;
      throw err;
    }
    return data;
  },
  get(path, params) {
    if (params) {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '') qs.set(k, v); });
      const s = qs.toString();
      if (s) path += '?' + s;
    }
    return this.request('GET', path);
  },
  post(path, body) { return this.request('POST', path, body || {}); },
  put(path, body) { return this.request('PUT', path, body || {}); },
  del(path, body) { return this.request('DELETE', path, body); },
};
