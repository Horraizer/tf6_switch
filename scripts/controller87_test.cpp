// Host contract test. HID handles are mocked, never real controller inputs.
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include "ps2/tf6_meter.hpp"
enum HidNpadIdType { HidNpadIdType_No1 = 0, HidNpadIdType_Handheld = 32 };
enum HidNpadStyleTag { Pro=1, Handheld=2, Pair=4, Single=8 };
constexpr unsigned HidNpadStyleSet_NpadStandard=31, HidNpadStyleSet_NpadFullCtrl=7;
struct HidVibrationValue { float amp_low, freq_low, amp_high, freq_high; };
struct HidVibrationDeviceHandle { int id; };
static unsigned styles[33], sends, inits, sides;
static int target;
static bool fail_init, fail_send;
static HidVibrationValue last;
unsigned hidGetNpadStyleSet(HidNpadIdType id) { return styles[id]; }
int hidInitializeVibrationDevices(HidVibrationDeviceHandle *p, int n, HidNpadIdType id, HidNpadStyleTag s) {
    ++inits;
    assert(styles[id] & s);
    for(int i=0;i<n;++i) p[i].id=id;
    return fail_init;
}
int hidSendVibrationValues(const HidVibrationDeviceHandle *p,const HidVibrationValue *v,int n) {
    assert(n==1 || n==2);
    ++sends;
    sides=n;
    target=p[0].id;
    last=v[0];
    for(int i=0;i<n;++i) {
        assert(v[i].amp_low==last.amp_low && v[i].amp_high==last.amp_high);
        assert(v[i].amp_low>=0 && v[i].amp_low<=1 && v[i].amp_high>=0 && v[i].amp_high<=1);
        assert(v[i].freq_low==160 && v[i].freq_high==320);
    }
    return fail_send;
}
#define R_FAILED(x) ((x)!=0)
#include "tf6_rumble.hpp"
int main() {
    using namespace tf6;
    meter::start();
    bool enabled=std::getenv("TF6_FPS") && *std::getenv("TF6_FPS")=='1';
    assert(meter::on.load()==enabled);
    meter::chord(true); meter::chord(true);
    assert(meter::on.load()!=enabled);
    meter::chord(false); meter::chord(true);
    assert(meter::on.load()==enabled);
    auto &out=feedback::ports[0];
    styles[32]=Handheld;
    out.poll(0,0,0,0);
    assert(!sends && !inits);
    out.poll(0,0x7f01,10,1);
    assert(target==32 && sides==2 && sends==1 && last.amp_high>0 && std::abs(last.amp_low-127.f/255)<0.001f);
    out.poll(0,0x7f01,20,2);
    assert(sends==1);
    out.poll(0,0,22,3);
    assert(sends==2 && !last.amp_high && !last.amp_low);
    styles[32]=0;
    styles[0]=Pair;
    out.poll(0,1,24,4);
    assert(sides==2 && target==0 && !last.amp_low && last.amp_high);
    out.poll(0,1,225,4);
    assert(!last.amp_high);
    styles[1]=Pro;
    out.poll(1,0xff00,230,5);
    assert(target==1 && sides==2 && last.amp_low==1 && !last.amp_high);
    styles[1]=Single;
    out.poll(1,0xff00,350,6);
    assert(sides==1);
    feedback::reset();
    assert(!last.amp_low && !out.count);
    fail_init=true;
    out.poll(1,1,360,7);
    assert(!out.count);
    unsigned old=inits;
    fail_init=false;
    out.poll(1,1,370,8);
    assert(inits==old);
    fail_send=true;
    out.poll(1,1,900,9);
    assert(!out.count);
    fail_send=false;
    out.poll(1,1,1450,10);
    assert(last.amp_high);
    feedback::reset();
    assert(!last.amp_high);
    std::puts("OK: FPS toggle, HID routing, amplitudes, stop, retry and cleanup");
}
