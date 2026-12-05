"""slim: drop libstdc++ (malloc-based AdVec, no iostream), keep ALL arithmetic untouched."""
base = open(r"E:\lc_boost\work\adddec_v12.cpp", encoding="latin-1").read()

# 1) remove iostream, add AdVec before namespace hint
old_inc = "#include <iostream>\n"
assert old_inc in base
ADVEC = r"""#include <iosfwd>
#include <cstdlib>
#include <cstring>
#include <type_traits>

// ---- minimal malloc-based vector so the binary does not need libstdc++ ----
template <typename T, typename Alloc = void>
class AdVec {
public:
    AdVec() = default;
    explicit AdVec(size_t n) { resize(n); }
    AdVec(const T *first, const T *last) { assign(first, size_t(last - first)); }
    AdVec(const AdVec &o) { assign(o.p_, o.n_); }
    AdVec &operator=(const AdVec &o) { if (this != &o) assign(o.p_, o.n_); return *this; }
    ~AdVec() { release(); }
    void assign(const T *s, size_t n) { resize(n); if (n) std::memcpy(p_, s, n * sizeof(T)); }
    void resize(size_t n) {
        if (n > cap_) grow(n);
        if (n > n_) std::memset((void *)(p_ + n_), 0, (n - n_) * sizeof(T));
        n_ = n;
    }
    void reserve(size_t n) { if (n > cap_) grow(n); }
    void clear() { n_ = 0; }
    void push_back(T v) { if (n_ == cap_) grow(n_ + 1); p_[n_++] = v; }
    T *data() { return p_; }
    const T *data() const { return p_; }
    size_t size() const { return n_; }
    size_t capacity() const { return cap_; }
    bool empty() const { return n_ == 0; }
    T &back() { return p_[n_ - 1]; }
    const T &back() const { return p_[n_ - 1]; }
    T &operator[](size_t i) { return p_[i]; }
    const T &operator[](size_t i) const { return p_[i]; }
    T *begin() { return p_; }
    T *end() { return p_ + n_; }
    const T *begin() const { return p_; }
    const T *end() const { return p_ + n_; }
private:
    void grow(size_t need) {
        size_t nc = cap_ ? cap_ * 2 : 8;
        if (nc < need) nc = need;
        T *np;
        if constexpr (std::is_void<Alloc>::value) {
            np = static_cast<T *>(std::realloc(p_, nc * sizeof(T)));
            if (!np) std::abort();
        } else {
            Alloc a;
            np = a.allocate(nc);
            if (!np) std::abort();
            if (p_) { std::memcpy((void *)np, p_, n_ * sizeof(T)); a.deallocate(p_, cap_); }
        }
        p_ = np; cap_ = nc;
    }
    void release() {
        if (!p_) return;
        if constexpr (std::is_void<Alloc>::value) std::free(p_);
        else { Alloc a; a.deallocate(p_, cap_); }
        p_ = nullptr; n_ = cap_ = 0;
    }
    T *p_ = nullptr;
    size_t n_ = 0, cap_ = 0;
};

"""
base = base.replace(old_inc, ADVEC)

# 2) all std::vector -> AdVec
base = base.replace("std::vector<", "AdVec<")

# 3) throw std::bad_alloc() -> abort()
base = base.replace("throw std::bad_alloc();", "std::abort();")

# 4) kill the iostream-only debug members (all unused)
old_print1 = """        void print() const
        {
            std::cout << '(' << real.x0 << ',' << imag.x0 << ") "
                      << '(' << real.x1 << ',' << imag.x1 << ")\\n";
        }"""
assert old_print1 in base
base = base.replace(old_print1, """        void print() const {}""")

old_print2 = """        void print() const
        {
            std::cout << toString();
        }
        friend std::istream &operator>>(std::istream &is, Integer &num)
        {
            static std::string tmp;
            tmp.clear();
            is >> tmp;
            num.fromString(tmp);
            return is;
        }
        friend std::ostream &operator<<(std::ostream &os, const Integer &num)
        {
            return os << num.toString();
        }"""
assert old_print2 in base
base = base.replace(old_print2, """        void print() const {}""")

open(r"E:\lc_boost\work\adddec_slim.cpp", "w", encoding="latin-1").write(base)
print("slim written", len(base))
