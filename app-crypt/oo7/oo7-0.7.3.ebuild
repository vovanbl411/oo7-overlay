# Copyright 2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

RUST_MIN_VER="1.95.0"
MESON_MIN_VER="1.7"

CRATES="
	aes@0.9.4
	aho-corasick@1.1.5
	anstream@1.0.0
	anstyle@1.0.14
	anstyle-parse@1.0.0
	anstyle-query@1.1.5
	anstyle-wincon@3.0.11
	anyhow@1.0.104
	ashpd@0.14.2
	async-channel@2.5.0
	async-fs@2.2.0
	async-io@2.6.0
	async-lock@3.5.0
	async-task@4.7.1
	async-trait@0.1.92
	atomic-waker@1.1.2
	autocfg@1.5.1
	base64@0.23.1
	bitflags@2.13.2
	block@0.1.6
	block-buffer@0.12.1
	block-padding@0.4.2
	blocking@1.7.0
	blowfish@0.10.0
	bumpalo@3.20.4
	byteorder@1.5.0
	bytes@1.12.2
	cargo-credential@0.4.11
	cbc@0.2.1
	cc@1.11.2
	cfg-if@1.0.5
	cipher@0.5.2
	clap@4.6.8
	clap_builder@4.6.7
	clap_derive@4.6.8
	clap_lex@1.1.2
	cmov@0.5.4
	colorchoice@1.0.5
	concurrent-queue@2.5.0
	const-oid@0.10.3
	cpubits@0.1.1
	cpufeatures@0.3.1
	crossbeam-utils@0.8.23
	crypto-common@0.2.2
	ctutils@0.4.8
	deranged@0.5.9
	digest@0.11.3
	ecb@0.2.1
	endi@1.1.1
	errno@0.3.15
	event-listener@5.4.2
	event-listener-strategy@0.5.4
	fastrand@2.5.0
	find-msvc-tools@0.1.15
	foreign-types@0.3.2
	foreign-types-shared@0.1.1
	formatx@0.4.2
	futures-channel@0.3.34
	futures-core@0.3.34
	futures-io@0.3.34
	futures-lite@2.6.1
	futures-macro@0.3.34
	futures-task@0.3.34
	futures-util@0.3.34
	getrandom@0.3.4
	getrandom@0.4.3
	gettext-rs@0.8.0
	gettext-sys@0.27.0
	heck@0.5.0
	hermit-abi@0.5.3
	hex@0.4.3
	hkdf@0.13.0
	hmac@0.13.0
	hybrid-array@0.4.15
	inout@0.2.6
	is_terminal_polyfill@1.70.2
	itoa@1.0.19
	js-sys@0.3.107
	lazy_static@1.5.1
	libc@0.2.191
	libm@0.2.16
	linux-raw-sys@0.12.1
	locale_config@0.3.0
	lock_api@0.4.14
	log@0.4.35
	malloc_buf@0.0.6
	matchers@0.2.0
	md-5@0.11.0
	memchr@2.8.3
	memoffset@0.9.1
	mio@1.2.5
	nu-ansi-term@0.50.3
	num@0.4.3
	num-bigint@0.4.8
	num-bigint-dig@0.9.1
	num-complex@0.4.6
	num-conv@0.2.2
	num-integer@0.1.47
	num-iter@0.1.46
	num-rational@0.4.2
	num-traits@0.2.19
	num_threads@0.1.8
	objc@0.2.7
	objc-foundation@0.1.1
	objc_id@0.1.1
	once_cell@1.21.4
	once_cell_polyfill@1.70.2
	openssl@0.10.82
	openssl-macros@0.1.1
	openssl-sys@0.9.118
	ordered-stream@0.2.0
	parking@2.2.1
	parking_lot@0.12.5
	parking_lot_core@0.9.12
	pbkdf2@0.13.0
	pin-project-lite@0.2.17
	piper@0.2.5
	pkg-config@0.3.34
	polling@3.11.0
	portable-atomic@1.15.0
	powerfmt@0.2.1
	ppv-lite86@0.2.21
	proc-macro2@1.0.107
	pyo3@0.30.1
	pyo3-async-runtimes@0.30.0
	pyo3-build-config@0.30.1
	pyo3-ffi@0.30.1
	pyo3-macros@0.30.1
	pyo3-macros-backend@0.30.1
	quote@1.0.47
	r-efi@5.3.0
	r-efi@6.0.0
	rand@0.9.5
	rand_chacha@0.9.0
	rand_core@0.9.5
	redox_syscall@0.5.18
	regex@1.13.2
	regex-automata@0.4.19
	regex-syntax@0.8.12
	rpassword@7.5.5
	rtoolbox@0.0.6
	rustix@1.1.6
	rustversion@1.0.23
	scopeguard@1.2.0
	serde@1.0.229
	serde_bytes@0.11.19
	serde_core@1.0.229
	serde_derive@1.0.229
	serde_json@1.0.154
	serde_repr@0.1.21
	sha1@0.11.0
	sha2@0.11.1
	sharded-slab@0.1.7
	shlex@2.0.1
	signal-hook-registry@1.4.8
	slab@0.4.12
	smallvec@1.16.6
	socket2@0.6.5
	strsim@0.11.1
	subtle@2.6.1
	syn@2.0.119
	syn@3.0.10
	target-lexicon@0.13.6
	temp-dir@0.1.16
	tempfile@3.27.0
	thiserror@2.0.21
	thiserror-impl@2.0.21
	thread_local@1.1.10
	time@0.3.55
	time-core@0.1.9
	time-macros@0.2.32
	tokio@1.54.1
	tokio-macros@2.7.2
	tokio-stream@0.1.19
	tracing@0.1.44
	tracing-attributes@0.1.31
	tracing-core@0.1.36
	tracing-journald@0.3.2
	tracing-log@0.2.0
	tracing-subscriber@0.3.23
	typenum@1.20.1
	uds_windows@1.2.1
	unicode-ident@1.0.27
	utf8parse@0.2.2
	uuid@1.29.3
	valuable@0.1.1
	vcpkg@0.2.15
	wasi@0.11.1+wasi-snapshot-preview1
	wasip2@1.0.4+wasi-0.2.12
	wasm-bindgen@0.2.130
	wasm-bindgen-macro@0.2.130
	wasm-bindgen-macro-support@0.2.130
	wasm-bindgen-shared@0.2.130
	winapi@0.3.9
	winapi-i686-pc-windows-gnu@0.4.0
	winapi-x86_64-pc-windows-gnu@0.4.0
	windows-link@0.2.1
	windows-sys@0.61.2
	winnow@1.0.5
	wit-bindgen@0.57.1
	zbus@6.3.0
	zbus_macros@6.3.0
	zbus_utils@6.1.0
	zcheapstr@1.2.0
	zerocopy@0.8.63
	zerocopy-derive@0.8.63
	zeroize@1.9.2
	zeroize_derive@1.5.0
	zgvariant@2.0.0
	zgvariant_derive@2.0.0
	zmij@1.0.23
	zruntime@0.2.3
"

inherit cargo meson pam systemd

DESCRIPTION="Freedesktop Secret Service daemon, portal backend and command-line client"
HOMEPAGE="https://github.com/linux-credentials/oo7"
SRC_URI="https://github.com/linux-credentials/oo7/archive/refs/tags/${PV}.tar.gz -> ${P}.tar.gz
	${CARGO_CRATE_URIS}"

LICENSE="MIT
	Apache-2.0 Apache-2.0-with-LLVM-exceptions BSD Unicode-3.0"
SLOT="0"
KEYWORDS="~amd64"
IUSE="+pam portal systemd test"
REQUIRED_USE="portal? ( systemd )"
RESTRICT="!test? ( test )"

RDEPEND="
	pam? ( sys-libs/pam )
	systemd? ( sys-apps/systemd )
	portal? ( sys-apps/xdg-desktop-portal )
"
BDEPEND="
	sys-devel/gettext
	test? ( pam? ( >=sys-libs/pam-1.4.0 ) )
"

# Upstream Meson targets run Cargo from the build directory without a
# --manifest-path. Keep each Meson build inside its workspace member.
_oo7_meson_components() {
	echo server
	use pam && echo pam
	use portal && echo portal
	return 0
}

src_configure() {
	cargo_src_configure --frozen
	cargo_env "${CARGO}" metadata --frozen --format-version 1 >/dev/null || die

	local component BUILD_DIR EMESON_SOURCE
	local -a emesonargs
	for component in $(_oo7_meson_components); do
		EMESON_SOURCE="${S}/${component}"
		BUILD_DIR="${EMESON_SOURCE}/gentoo-build"
		emesonargs=( --libexecdir=libexec -Dprofile=$(usex debug development default) )
		if [[ ${component} == pam ]]; then
			emesonargs+=( -Dpam_moduledir="$(getpam_mod_dir)" )
		else
			emesonargs+=( "$(meson_feature systemd)" )
			if use systemd; then
				emesonargs+=( -Dsystemduserunitdir="$(systemd_get_userunitdir)" )
			fi
		fi
		meson_src_configure
	done
}

src_compile() {
	local component BUILD_DIR
	for component in $(_oo7_meson_components); do
		BUILD_DIR="${S}/${component}/gentoo-build"
		cargo_env meson_src_compile || die
	done
	cargo_src_compile -p oo7-cli
}

src_test() {
	cargo_src_test -p oo7 --features tokio,native_crypto,schema
	cargo_src_test -p oo7-daemon
	cargo_src_test -p kwallet-parser
	if use pam; then
		cargo_src_test -p oo7-pam
	fi
}

src_install() {
	local component BUILD_DIR
	for component in $(_oo7_meson_components); do
		BUILD_DIR="${S}/${component}/gentoo-build"
		meson_install
	done
	dobin "$(cargo_target_dir)/oo7-cli"
	einstalldocs
}
