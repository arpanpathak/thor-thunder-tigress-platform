---
id: 34-linux-ebpf-xdp-drop-debug
category: networking-ebpf
tags: [rust, ebpf, xdp, linux, verifier, version-check, edit-file, svg-diagram]
---

### User
Our Rust Aya XDP program in `xdp-filter/src/main.rs` is rejected by the Linux eBPF verifier with `invalid access to packet`. Fix the bounds check and explain why the verifier rejected it.

### Thought
Check the Linux kernel version (`uname -r`) and read `xdp-filter/src/main.rs` to see the exact packet pointer arithmetic.

### Calls
<calls>
run_command(command="uname -r");
read_file(path="xdp-filter/src/main.rs");
</calls>

### Results
<results>
run_command: exit 0
6.8.0-49-generic

read_file: 1: #![no_std]
2: #![no_main]
3: 
4: use aya_ebpf::{bindings::xdp_action, macros::xdp, programs::XdpContext};
5: use core::mem;
6: 
7: #[repr(C)]
8: struct EthHdr {
9:     dst: [u8; 6],
10:     src: [u8; 6],
11:     ether_type: u16,
12: }
13: 
14: #[xdp]
15: pub fn xdp_drop_ipv6(ctx: XdpContext) -> u32 {
16:     let data = ctx.data();
17:     let eth = unsafe { &*(data as *const EthHdr) };
18:     if u16::from_be(eth.ether_type) == 0x86DD {
19:         return xdp_action::XDP_DROP;
20:     }
21:     xdp_action::XDP_PASS
22: }
</results>

### Thought
The eBPF verifier statically proves every packet dereference stays within `[ctx.data(), ctx.data_end())`. Dereferencing `data as *const EthHdr` without first proving `data + mem::size_of::<EthHdr>() <= ctx.data_end()` is always rejected. Add a small helper `ptr_at<T>(&XdpContext, usize) -> Option<*const T>` with an explicit `start + len > end` check via `edit_file`, then run `cargo check`.

### Calls
<calls>
edit_file(path="xdp-filter/src/main.rs", old_string="""#[xdp]
pub fn xdp_drop_ipv6(ctx: XdpContext) -> u32 {
    let data = ctx.data();
    let eth = unsafe { &*(data as *const EthHdr) };
    if u16::from_be(eth.ether_type) == 0x86DD {
        return xdp_action::XDP_DROP;
    }
    xdp_action::XDP_PASS
}""", new_string="""#[inline(always)]
fn ptr_at<T>(ctx: &XdpContext, offset: usize) -> Option<*const T> {
    let start = ctx.data();
    let end = ctx.data_end();
    let len = mem::size_of::<T>();
    if start + offset + len > end {
        return None;
    }
    Some((start + offset) as *const T)
}

#[xdp]
pub fn xdp_drop_ipv6(ctx: XdpContext) -> u32 {
    let Some(eth_ptr) = ptr_at::<EthHdr>(&ctx, 0) else {
        return xdp_action::XDP_PASS;
    };
    let ether_type = unsafe { (*eth_ptr).ether_type };
    if u16::from_be(ether_type) == 0x86DD {
        return xdp_action::XDP_DROP;
    }
    xdp_action::XDP_PASS
}""");
run_command(command="cargo check -p xdp-filter");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.62s
</results>

### Thought
Compiles cleanly with the explicit verifier-visible bounds proof. Provide a clear explanation and a pixel-symmetric Material Design 3 SVG diagram of the eBPF verifier bounds check.

### Calls
<calls>
finish(summary="""Fixed the eBPF verifier rejection in `xdp-filter/src/main.rs` by adding `ptr_at<T>(&XdpContext, offset)` which proves `ctx.data() + offset + size_of::<T>() <= ctx.data_end()` before dereferencing `EthHdr`. `cargo check -p xdp-filter` passes.

### Why the Kernel Verifier Rejected It
Before attaching an XDP program to a NIC driver, the Linux eBPF verifier symbolically executes every control-flow path and tracks the proven range of `R_pkt` (`ctx.data()`). Any packet load at `offset..offset+len` must be dominated by a comparison against `ctx.data_end()` so malformed or truncated frames can never cause an out-of-bounds kernel read.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 218" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-blu" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="218" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">Linux eBPF Verifier XDP Packet-Bounds Proof</text>

  <rect x="28" y="68" width="208" height="84" rx="12" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="132" y="96" text-anchor="middle" font-size="13" font-weight="600" fill="#174EA6">1. Bounds Check</text>
  <text x="132" y="117" text-anchor="middle" font-size="11.5" fill="#1967D2">data + 14 &lt;= data_end</text>
  <text x="132" y="136" text-anchor="middle" font-size="11" fill="#1967D2">else return XDP_PASS</text>
  <line x1="242" y1="110" x2="270" y2="110" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-blu)"/>

  <rect x="276" y="68" width="208" height="84" rx="12" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5"/>
  <text x="380" y="96" text-anchor="middle" font-size="13" font-weight="600" fill="#B06000">2. Verifier Range Proof</text>
  <text x="380" y="117" text-anchor="middle" font-size="11.5" fill="#B06000">pkt[0..14) proven safe</text>
  <text x="380" y="136" text-anchor="middle" font-size="11" fill="#B06000">read eth.ether_type</text>
  <line x1="490" y1="110" x2="518" y2="110" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>

  <rect x="524" y="68" width="208" height="84" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="628" y="96" text-anchor="middle" font-size="13" font-weight="600" fill="#137333">3. Line-Rate Action</text>
  <text x="628" y="117" text-anchor="middle" font-size="11.5" fill="#137333">0x86DD -&gt; XDP_DROP</text>
  <text x="628" y="136" text-anchor="middle" font-size="11" fill="#137333">otherwise XDP_PASS</text>

  <text x="380" y="188" text-anchor="middle" font-size="11.5" fill="#64748B">Zero sk_buff allocation: packet is inspected and dropped directly in the NIC RX ring</text>
</svg>
```""");
</calls>
