// gbadbg: gbarun plus mGBA debugger hooks (needs libmgba built with -DUSE_DEBUGGERS=ON,
// see build_dbg.sh). Same script commands as gbarun, plus:
//   watch ADDR LEN r|w|rw [MAX]   log every access (PC, addr, value) to ADDR..ADDR+LEN-1, at most MAX lines
//   bp ADDR [MAX]                  log registers each time ADDR executes (thumb address, no |1)
//   regs                           print registers
// Log lines go to stdout:  W pc=... addr=... old=... new=...  /  B pc=... r0..r7 lr sp
#include <mgba/flags.h>
#include <mgba/core/core.h>
#include <mgba/core/config.h>
#include <mgba/core/serialize.h>
#include <mgba/debugger/debugger.h>
#include <mgba/internal/arm/arm.h>
#include <mgba-util/vfs.h>
#include <png.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static struct mCore* core;
static mColor* buf;
static unsigned W = 240, H = 160;
static struct mDebugger dbg;
static struct mDebuggerModule mod;
static int attached = 0;
static long hits = 0, maxhits = 1000;

static int parseKeys(const char* s) {
	int k = 0;
	char tmp[256];
	strncpy(tmp, s, 255); tmp[255] = 0;
	for (char* t = strtok(tmp, "+"); t; t = strtok(NULL, "+")) {
		if (!strcmp(t, "A")) k |= 1 << 0;
		else if (!strcmp(t, "B")) k |= 1 << 1;
		else if (!strcmp(t, "SEL")) k |= 1 << 2;
		else if (!strcmp(t, "START")) k |= 1 << 3;
		else if (!strcmp(t, "RIGHT")) k |= 1 << 4;
		else if (!strcmp(t, "LEFT")) k |= 1 << 5;
		else if (!strcmp(t, "UP")) k |= 1 << 6;
		else if (!strcmp(t, "DOWN")) k |= 1 << 7;
		else if (!strcmp(t, "R")) k |= 1 << 8;
		else if (!strcmp(t, "L")) k |= 1 << 9;
		else if (!strcmp(t, "NONE")) ;
		else fprintf(stderr, "bad key %s\n", t);
	}
	return k;
}

static void frame(void) {
	if (attached) mDebuggerRunFrame(&dbg);
	else core->runFrame(core);
}

static void run(int keys, int n) {
	core->setKeys(core, keys);
	for (int i = 0; i < n; i++) frame();
}

static void shot(const char* fn) {
	FILE* f = fopen(fn, "wb");
	if (!f) { perror(fn); return; }
	png_structp p = png_create_write_struct(PNG_LIBPNG_VER_STRING, 0, 0, 0);
	png_infop info = png_create_info_struct(p);
	png_init_io(p, f);
	png_set_IHDR(p, info, W, H, 8, PNG_COLOR_TYPE_RGB, PNG_INTERLACE_NONE, PNG_COMPRESSION_TYPE_DEFAULT, PNG_FILTER_TYPE_DEFAULT);
	png_write_info(p, info);
	unsigned char row[240 * 3];
	for (unsigned y = 0; y < H; y++) {
		for (unsigned x = 0; x < W; x++) {
			uint32_t c = buf[y * W + x];
			row[x * 3] = c & 0xFF; row[x * 3 + 1] = (c >> 8) & 0xFF; row[x * 3 + 2] = (c >> 16) & 0xFF;
		}
		png_write_row(p, row);
	}
	png_write_end(p, info);
	png_destroy_write_struct(&p, &info);
	fclose(f);
}

static void regs(const char* tag) {
	struct ARMCore* cpu = core->cpu;
	int thumb = cpu->cpsr.t;
	uint32_t pc = cpu->gprs[15] - (thumb ? 4 : 8);
	printf("%s pc=%08x r0=%08x r1=%08x r2=%08x r3=%08x r4=%08x r5=%08x r6=%08x r7=%08x lr=%08x sp=%08x\n",
	       tag, pc, cpu->gprs[0], cpu->gprs[1], cpu->gprs[2], cpu->gprs[3], cpu->gprs[4], cpu->gprs[5],
	       cpu->gprs[6], cpu->gprs[7], cpu->gprs[14], cpu->gprs[13]);
}

static void entered(struct mDebuggerModule* m, enum mDebuggerEntryReason reason, struct mDebuggerEntryInfo* info) {
	if (hits < maxhits) {
		struct ARMCore* cpu = core->cpu;
		uint32_t pc = cpu->gprs[15] - (cpu->cpsr.t ? 4 : 8);
		if (reason == DEBUGGER_ENTER_WATCHPOINT && info)
			printf("W pc=%08x addr=%08x w=%d old=%x new=%x acc=%d lr=%08x\n", pc, info->address, info->width,
			       info->type.wp.oldValue, info->type.wp.newValue, info->type.wp.accessType, cpu->gprs[14]);
		else if (reason == DEBUGGER_ENTER_BREAKPOINT)
			regs("B");
	}
	hits++;
	m->isPaused = false;
}

static void attach(void) {
	if (attached) return;
	mDebuggerInit(&dbg);
	memset(&mod, 0, sizeof mod);
	mod.type = DEBUGGER_CUSTOM;
	mod.entered = entered;
	mDebuggerAttachModule(&dbg, &mod);
	mDebuggerAttach(&dbg, core);
	dbg.state = DEBUGGER_RUNNING;
	attached = 1;
}

static void nolog(struct mLogger* l, int cat, enum mLogLevel lvl, const char* fmt, va_list args) {
	(void) l; (void) cat; (void) lvl; (void) fmt; (void) args;
}
static struct mLogger quiet = { .log = nolog };

int main(int argc, char** argv) {
	if (argc < 2) { fprintf(stderr, "usage: gbadbg ROM [-s SAV] < script\n"); return 2; }
	mLogSetDefaultLogger(&quiet);
	const char* sav = NULL;
	for (int i = 2; i < argc; i++) if (!strcmp(argv[i], "-s") && i + 1 < argc) sav = argv[++i];
	core = mCoreFind(argv[1]);
	if (!core) { fprintf(stderr, "no core\n"); return 1; }
	core->init(core);
	mCoreInitConfig(core, NULL);
	struct mCoreOptions opts = { .useBios = false, .skipBios = true, .volume = 0 };
	mCoreConfigLoadDefaults(&core->config, &opts);
	mCoreLoadConfig(core);
	core->baseVideoSize(core, &W, &H);
	buf = calloc(W * H, sizeof(mColor));
	core->setVideoBuffer(core, buf, W);
	if (!mCoreLoadFile(core, argv[1])) { fprintf(stderr, "load fail\n"); return 1; }
	if (sav) {
		struct VFile* vf = VFileOpen(sav, O_CREAT | O_RDWR);
		if (vf) core->loadSave(core, vf);
	}
	core->reset(core);
	char line[1024];
	int lineno = 0;
	while (fgets(line, sizeof line, stdin)) {
		lineno++;
		char cmd[64] = "", a[512] = "", b[512] = "", c[512] = "", d[512] = "";
		char* h = strchr(line, '#'); if (h) *h = 0;
		int n = sscanf(line, "%63s %511s %511s %511s %511s", cmd, a, b, c, d);
		if (n <= 0) continue;
		if (!strcmp(cmd, "wait")) run(0, atoi(a));
		else if (!strcmp(cmd, "hold")) run(parseKeys(a), atoi(b));
		else if (!strcmp(cmd, "tap")) { run(parseKeys(a), 4); run(0, n > 2 ? atoi(b) : 20); }
		else if (!strcmp(cmd, "mash")) { int k = parseKeys(a), cnt = atoi(b), g = n > 3 ? atoi(c) : 20; for (int i = 0; i < cnt; i++) { run(k, 4); run(0, g); } }
		else if (!strcmp(cmd, "shot")) shot(a);
		else if (!strcmp(cmd, "save")) { struct VFile* vf = VFileOpen(a, O_CREAT | O_TRUNC | O_RDWR); mCoreSaveStateNamed(core, vf, SAVESTATE_SAVEDATA); vf->close(vf); }
		else if (!strcmp(cmd, "load")) { struct VFile* vf = VFileOpen(a, O_RDONLY); if (!vf) { fprintf(stderr, "no state %s\n", a); return 1; } mCoreLoadStateNamed(core, vf, SAVESTATE_SAVEDATA); vf->close(vf); }
		else if (!strcmp(cmd, "w8")) core->busWrite8(core, strtoul(a, 0, 0), strtoul(b, 0, 0));
		else if (!strcmp(cmd, "w16")) core->busWrite16(core, strtoul(a, 0, 0), strtoul(b, 0, 0));
		else if (!strcmp(cmd, "w32")) core->busWrite32(core, strtoul(a, 0, 0), strtoul(b, 0, 0));
		else if (!strcmp(cmd, "r32")) printf("%08lx: %08x\n", strtoul(a, 0, 0), core->busRead32(core, strtoul(a, 0, 0)));
		else if (!strcmp(cmd, "dump")) { FILE* f = fopen(c, "wb"); uint32_t ad = strtoul(a, 0, 0), len = strtoul(b, 0, 0); for (uint32_t i = 0; i < len; i++) fputc(core->busRead8(core, ad + i), f); fclose(f); }
		else if (!strcmp(cmd, "reset")) core->reset(core);
		else if (!strcmp(cmd, "echo")) printf("%s %s %s\n", a, b, c);
		else if (!strcmp(cmd, "regs")) regs("R");
		else if (!strcmp(cmd, "watch")) {
			attach();
			struct mWatchpoint wp = { 0 };
			wp.segment = -1;
			wp.minAddress = strtoul(a, 0, 0);
			wp.maxAddress = wp.minAddress + strtoul(b, 0, 0);
			wp.type = !strcmp(c, "w") ? WATCHPOINT_WRITE : !strcmp(c, "r") ? WATCHPOINT_READ : WATCHPOINT_RW;
			if (n > 4) maxhits = atol(d);
			dbg.platform->setWatchpoint(dbg.platform, &mod, &wp);
		} else if (!strcmp(cmd, "bp")) {
			attach();
			struct mBreakpoint bp = { 0 };
			bp.segment = -1;
			bp.address = strtoul(a, 0, 0);
			bp.type = BREAKPOINT_HARDWARE;
			if (n > 2) maxhits = atol(b);
			dbg.platform->setBreakpoint(dbg.platform, &mod, &bp);
		}
		else fprintf(stderr, "line %d: unknown %s\n", lineno, cmd);
		fflush(stdout);
	}
	core->deinit(core);
	return 0;
}
