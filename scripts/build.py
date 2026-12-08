#!/usr/bin/env python3
"""Build one Orca icon theme from JetBrains New UI file icons.

Icons are downloaded from the public repository
https://github.com/JetBrains/intellij-community at the current master commit.
Orca stores one selected icon theme and cannot switch it with the app theme,
so the universal pack merges each light/dark pair into colors that read on both
backgrounds (see universal.py). A glyph without a ``*_dark.svg`` twin is only
neutralized.
"""

import json
import re
import shutil
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath

from universal import merge_universal, neutralize

REPO = "JetBrains/intellij-community"
HERE = Path(__file__).resolve().parent.parent
ICONS = HERE / "icons"
# Hand-added glyphs not in intellij-community. A glyph with a *_dark.svg twin is
# merged like upstream pairs; one without is copied as-is.
LOCAL = {p.name: p for p in (HERE / "extra-icons").glob("*.svg") if not p.stem.endswith("_dark")}

FT = "platform/icons/src/expui/fileTypes"
LANG = "platform/icons/src/expui/language"
NODES = "platform/icons/src/expui/nodes"
KT = "plugins/kotlin/base/resources/resources/org/jetbrains/kotlin/idea/icons/expui"
PY = "python/python-parser/resources/icons/com/jetbrains/python/parser/expui"

EXT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9+._-]{0,31}$")
NAME_RE = re.compile(r"^[^\\/\x00-\x1f]{1,128}$")
TAG_RE = re.compile(r"<([A-Za-z][\w:.-]*)")
ALLOWED_TAGS = {
    "svg",
    "g",
    "path",
    "circle",
    "ellipse",
    "rect",
    "line",
    "polyline",
    "polygon",
    "title",
    "desc",
    "defs",
    "clipPath",
    "mask",
    "linearGradient",
    "radialGradient",
    "stop",
}

# Destination file name -> path in JetBrains/intellij-community.
SOURCES = {
    "ignored.svg": f"{FT}/ignored.svg",
    "text.svg": f"{FT}/text.svg",
    "java.svg": f"{FT}/java.svg",
    "javaClass.svg": f"{FT}/javaClass.svg",
    "javaScript.svg": f"{FT}/javaScript.svg",
    "typeScript.svg": f"{FT}/typeScript.svg",
    "json.svg": f"{FT}/json.svg",
    "jsonSchema.svg": f"{FT}/jsonSchema.svg",
    "html.svg": f"{FT}/html.svg",
    "css.svg": f"{FT}/css.svg",
    "xml.svg": f"{FT}/xml.svg",
    "yaml.svg": f"{FT}/yaml.svg",
    "toml.svg": f"{FT}/toml.svg",
    "markdown.svg": f"{FT}/markdown.svg",
    "vue.svg": f"{FT}/vue.svg",
    "graphql.svg": f"{FT}/graphql.svg",
    "gradle.svg": f"{FT}/gradle.svg",
    "groovy.svg": f"{FT}/groovy.svg",
    "docker.svg": f"{FT}/docker.svg",
    "editorConfig.svg": f"{FT}/editorConfig.svg",
    "http.svg": f"{FT}/http.svg",
    "jupyter.svg": f"{FT}/jupyter.svg",
    "terraform.svg": f"{FT}/terraform.svg",
    "bazel.svg": f"{FT}/bazel.svg",
    "c.svg": f"{FT}/c.svg",
    "cpp.svg": f"{FT}/cpp.svg",
    "h.svg": f"{FT}/h.svg",
    "csharp.svg": f"{FT}/Csharp.svg",
    "shell.svg": f"{FT}/shell.svg",
    "sql.svg": f"{FT}/sql.svg",
    "csv.svg": f"{FT}/csv.svg",
    "properties.svg": f"{FT}/properties.svg",
    "config.svg": f"{FT}/config.svg",
    "archive.svg": f"{FT}/archive.svg",
    "font.svg": f"{FT}/font.svg",
    "image.svg": f"{FT}/image.svg",
    "perl.svg": f"{FT}/perl.svg",
    "patch.svg": f"{FT}/patch.svg",
    "swift.svg": f"{FT}/swiftLang.svg",
    "scala.svg": f"{LANG}/scala.svg",
    "xsd.svg": f"{FT}/xsd.svg",
    "xhtml.svg": f"{FT}/xhtml.svg",
    "jsp.svg": f"{FT}/jsp.svg",
    "jspx.svg": f"{FT}/jspx.svg",
    "binary.svg": f"{FT}/binaryData.svg",
    "i18n.svg": f"{FT}/i18n.svg",
    "idl.svg": f"{FT}/idl.svg",
    "windows.svg": f"{FT}/microsoftWindows.svg",
    "rst.svg": f"{FT}/rst.svg",
    "folder.svg": f"{NODES}/folder.svg",
    "folderTest.svg": f"{NODES}/testSourceFolder.svg",
    "kotlin.svg": f"{KT}/kotlin.svg",
    "kotlinScript.svg": f"{KT}/kotlinScript.svg",
    "kotlinGradle.svg": f"{KT}/kotlinGradleScript.svg",
    "python.svg": f"{PY}/python.svg",
    "ideaModule.svg": f"{FT}/ideaModule.svg",
    "php.svg": f"{LANG}/php.svg",
    "diagram.svg": f"{FT}/diagram.svg",
    "manifest.svg": f"{FT}/manifest.svg",
    "wsdl.svg": f"{FT}/wsdl.svg",
    "user.svg": "platform/icons/src/expui/general/user.svg",
}


FILE_EXTENSIONS = {
    "java": "java.svg",
    "class": "javaClass.svg",
    "kt": "kotlin.svg",
    "kts": "kotlinScript.svg",
    "gradle.kts": "kotlinGradle.svg",
    "js": "javaScript.svg",
    "mjs": "javaScript.svg",
    "cjs": "javaScript.svg",
    "jsx": "javaScript.svg",
    "ts": "typeScript.svg",
    "mts": "typeScript.svg",
    "cts": "typeScript.svg",
    "d.ts": "typeScript.svg",
    "tsx": "typeScript.svg",
    "json": "json.svg",
    "jsonc": "json.svg",
    "json5": "json.svg",
    "jsonl": "json.svg",
    "html": "html.svg",
    "htm": "html.svg",
    "xhtml": "xhtml.svg",
    "css": "css.svg",
    "scss": "css.svg",
    "sass": "css.svg",
    "less": "css.svg",
    "xml": "xml.svg",
    "plist": "xml.svg",
    "svg": "image.svg",
    "png": "image.svg",
    "jpg": "image.svg",
    "jpeg": "image.svg",
    "gif": "image.svg",
    "webp": "image.svg",
    "ico": "image.svg",
    "bmp": "image.svg",
    "avif": "image.svg",
    "tif": "image.svg",
    "tiff": "image.svg",
    "yml": "yaml.svg",
    "yaml": "yaml.svg",
    "toml": "toml.svg",
    "md": "markdown.svg",
    "mdx": "markdown.svg",
    "markdown": "markdown.svg",
    "rst": "rst.svg",
    "sh": "shell.svg",
    "bash": "shell.svg",
    "zsh": "shell.svg",
    "fish": "shell.svg",
    "ps1": "windows.svg",
    "csh": "shell.svg",
    "iml": "ideaModule.svg",
    "php": "php.svg",
    "go": "go.svg",
    "sbt": "scala.svg",
    "avsc": "json.svg",
    "bazel": "bazel.svg",
    "bazelrc": "config.svg",
    "cnf": "config.svg",
    "puml": "diagram.svg",
    "tab": "csv.svg",
    "webmanifest": "manifest.svg",
    "wsdl": "wsdl.svg",
    "xsl": "xml.svg",
    "xslt": "xml.svg",
    "ownership": "user.svg",
    "bat": "windows.svg",
    "cmd": "windows.svg",
    "py": "python.svg",
    "pyi": "python.svg",
    "pyw": "python.svg",
    "cs": "csharp.svg",
    "csx": "csharp.svg",
    "c": "c.svg",
    "m": "c.svg",
    "h": "h.svg",
    "hh": "h.svg",
    "hpp": "h.svg",
    "hxx": "h.svg",
    "cpp": "cpp.svg",
    "cc": "cpp.svg",
    "cxx": "cpp.svg",
    "mm": "cpp.svg",
    "c++": "cpp.svg",
    "h++": "h.svg",
    "swift": "swift.svg",
    "scala": "scala.svg",
    "sc": "scala.svg",
    "gradle": "gradle.svg",
    "groovy": "groovy.svg",
    "gvy": "groovy.svg",
    "vue": "vue.svg",
    "graphql": "graphql.svg",
    "gql": "graphql.svg",
    "sql": "sql.svg",
    "tf": "terraform.svg",
    "tfvars": "terraform.svg",
    "hcl": "terraform.svg",
    "bzl": "bazel.svg",
    "ipynb": "jupyter.svg",
    "csv": "csv.svg",
    "tsv": "csv.svg",
    "properties": "properties.svg",
    "ini": "config.svg",
    "cfg": "config.svg",
    "conf": "config.svg",
    "http": "http.svg",
    "rest": "http.svg",
    "zip": "archive.svg",
    "jar": "archive.svg",
    "war": "archive.svg",
    "ear": "archive.svg",
    "nupkg": "archive.svg",
    "tar.gz": "archive.svg",
    "tgz": "archive.svg",
    "gz": "archive.svg",
    "bz2": "archive.svg",
    "xz": "archive.svg",
    "7z": "archive.svg",
    "rar": "archive.svg",
    "whl": "archive.svg",
    "exe": "binary.svg",
    "dll": "binary.svg",
    "so": "binary.svg",
    "dylib": "binary.svg",
    "pdb": "binary.svg",
    "wasm": "binary.svg",
    "bin": "binary.svg",
    "ttf": "font.svg",
    "otf": "font.svg",
    "woff": "font.svg",
    "woff2": "font.svg",
    "patch": "patch.svg",
    "diff": "patch.svg",
    "pl": "perl.svg",
    "pm": "perl.svg",
    "jsp": "jsp.svg",
    "jspx": "jspx.svg",
    "xsd": "xsd.svg",
    "resx": "i18n.svg",
    "xlf": "i18n.svg",
    "xliff": "i18n.svg",
    "proto": "idl.svg",
    "txt": "text.svg",
    "log": "text.svg",
    "props": "xml.svg",
    "targets": "xml.svg",
    "nuspec": "xml.svg",
}

FILE_NAMES = {
    "go.mod": "goMod.svg",
    "go.sum": "goSum.svg",
    "go.work": "goWork.svg",
    "go.work.sum": "goSum.svg",
    "readme": "markdown.svg",
    "license": "text.svg",
    "licence": "text.svg",
    "copying": "text.svg",
    "notice": "text.svg",
    "authors": "text.svg",
    "changelog": "text.svg",
    "dockerfile": "docker.svg",
    "dockerfile.dev": "docker.svg",
    "dockerfile.prod": "docker.svg",
    "containerfile": "docker.svg",
    "docker-compose.yml": "docker.svg",
    "docker-compose.yaml": "docker.svg",
    "compose.yml": "docker.svg",
    "compose.yaml": "docker.svg",
    "jenkinsfile": "groovy.svg",
    "makefile": "shell.svg",
    "gnumakefile": "shell.svg",
    "justfile": "shell.svg",
    "cmakelists.txt": "config.svg",
    "procfile": "config.svg",
    "pipfile": "python.svg",
    "pyproject.toml": "python.svg",
    "requirements.txt": "python.svg",
    "poetry.lock": "python.svg",
    "uv.lock": "python.svg",
    "cargo.toml": "toml.svg",
    "codeowners": "user.svg",
    ".gitignore": "ignored.svg",
    ".editorconfig": "editorConfig.svg",
    ".env": "config.svg",
    ".env.local": "config.svg",
    ".env.development": "config.svg",
    ".env.production": "config.svg",
    ".npmrc": "config.svg",
    "tsconfig.json": "json.svg",
    "jsconfig.json": "json.svg",
    "build.gradle": "gradle.svg",
    "settings.gradle": "gradle.svg",
    "pom.xml": "xml.svg",
    "build.bazel": "bazel.svg",
    "workspace": "bazel.svg",
    "workspace.bazel": "bazel.svg",
}

FOLDER_NAMES = {
    "vendor": "vendor.svg",
    "test": "folderTest.svg",
    "tests": "folderTest.svg",
    "__tests__": "folderTest.svg",
}

FOLDER_NAMES_EXPANDED: dict[str, str] = {}

# Icons left out of the pack. Legal review (2026-11-06) asked to omit files without a
# file-level license notice and unverified third-party logos before any publication:
# c, cpp, h, rst, bazel, csharp, jupyter, php, swift, vue. They are enabled for
# personal use only (2026-11-08); put them back here before sharing the pack.
UNVERIFIED: set[str] = set()


def verified(mapping: dict[str, str]) -> dict[str, str]:
    return {key: dest for key, dest in mapping.items() if dest not in UNVERIFIED}


# Icons from JetBrains IDE plugins kept in extra-icons/; they override the maps above.
FILE_EXTENSIONS.update({
    "test.js": "jsTest.svg",
    "spec.js": "jsTest.svg",
    "test.mjs": "jsTest.svg",
    "spec.mjs": "jsTest.svg",
    "test.cjs": "jsTest.svg",
    "spec.cjs": "jsTest.svg",
    "test.jsx": "jsxTest.svg",
    "spec.jsx": "jsxTest.svg",
    "test.ts": "tsTest.svg",
    "spec.ts": "tsTest.svg",
    "test.mts": "tsTest.svg",
    "spec.mts": "tsTest.svg",
    "test.cts": "tsTest.svg",
    "spec.cts": "tsTest.svg",
    "test.tsx": "tsxTest.svg",
    "spec.tsx": "tsxTest.svg",
    "less": "less.svg",
    "sass": "sass.svg",
    "scss": "sass.svg",
    "styl": "stylus.svg",
    "stylus": "stylus.svg",
    "haml": "haml.svg",
    "hbs": "handlebars.svg",
    "handlebars": "handlebars.svg",
    "rs": "rust.svg",
    "rb": "ruby.svg",
    "rake": "ruby.svg",
    "gemspec": "ruby.svg",
    "ru": "ruby.svg",
    "erb": "erb.svg",
    "rbs": "rbs.svg",
    "cmake": "cmake.svg",
    "cu": "cu.svg",
    "cuh": "cuh.svg",
    "s": "asm.svg",
    "asm": "asm.svg",
    "sln": "solution.svg",
    "slnx": "solution.svg",
    "csproj": "csproj.svg",
    "vbproj": "vbproj.svg",
    "fsproj": "fsproj.svg",
    "fs": "fsharp.svg",
    "fsx": "fsharpScript.svg",
    "fsi": "fsharpSignature.svg",
    "xaml": "xaml.svg",
    "axaml": "xaml.svg",
    "cshtml": "razorCSharp.svg",
    "razor": "razorCSharp.svg",
    "vbhtml": "razorVBasic.svg",
    "storyboard": "storyboard.svg",
    "xib": "xib.svg",
    "qml": "qml.svg",
    "rmd": "rMarkdown.svg",
    "unity": "unityFileUnity.svg",
    "prefab": "unityFileUnityPrefab.svg",
    "meta": "unityFileUnityMeta.svg",
    "asset": "unityFileUnityAsset.svg",
    "anim": "unityFileAnimationClip.svg",
    "controller": "unityFileAnimatorController.svg",
    "asmdef": "unityAsmdef.svg",
    "asmref": "unityAsmref.svg",
    "inputactions": "unityInputActions.svg",
    "uss": "uss.svg",
    "uxml": "uxml.svg",
    "uasset": "uasset.svg",
    "umap": "umap.svg",
})
FILE_NAMES.update({
    "package.json": "npm.svg",
    "package-lock.json": "npm.svg",
    "yarn.lock": "yarn.svg",
    ".yarnrc": "yarn.svg",
    ".yarnrc.yml": "yarn.svg",
    "eslint.config.js": "eslint.svg",
    "eslint.config.mjs": "eslint.svg",
    "eslint.config.cjs": "eslint.svg",
    "eslint.config.ts": "eslint.svg",
    ".eslintrc": "eslint.svg",
    ".eslintrc.js": "eslint.svg",
    ".eslintrc.cjs": "eslint.svg",
    ".eslintrc.json": "eslint.svg",
    ".eslintrc.yml": "eslint.svg",
    ".eslintrc.yaml": "eslint.svg",
    ".eslintignore": "eslint.svg",
    ".prettierrc": "prettier.svg",
    ".prettierrc.json": "prettier.svg",
    ".prettierrc.yml": "prettier.svg",
    ".prettierrc.yaml": "prettier.svg",
    ".prettierrc.js": "prettier.svg",
    ".prettierrc.cjs": "prettier.svg",
    ".prettierrc.mjs": "prettier.svg",
    "prettier.config.js": "prettier.svg",
    "prettier.config.mjs": "prettier.svg",
    "prettier.config.cjs": "prettier.svg",
    ".prettierignore": "prettier.svg",
    ".stylelintrc": "stylelint.svg",
    ".stylelintrc.json": "stylelint.svg",
    ".stylelintrc.js": "stylelint.svg",
    ".stylelintrc.cjs": "stylelint.svg",
    ".stylelintrc.yml": "stylelint.svg",
    "stylelint.config.js": "stylelint.svg",
    "stylelint.config.mjs": "stylelint.svg",
    "stylelint.config.cjs": "stylelint.svg",
    "cargo.toml": "cargo.svg",
    "cargo.lock": "cargoLock.svg",
    "gemfile": "rubyGems.svg",
    "gemfile.lock": "rubyGems.svg",
    "rakefile": "ruby.svg",
    "config.ru": "rack.svg",
    "cmakelists.txt": "cmake.svg",
    "meson.build": "meson.svg",
    "meson.options": "meson.svg",
    "meson_options.txt": "meson.svg",
    "docker-compose.yml": "dockerCompose.svg",
    "docker-compose.yaml": "dockerCompose.svg",
    "compose.yml": "dockerCompose.svg",
    "compose.yaml": "dockerCompose.svg",
})
FOLDER_NAMES.update({
    ".storybook": "storybook.svg",
    ".git": "folderGit.svg",
    ".vscode": "folderVSCode.svg",
    "docs": "folderDoc.svg",
    "doc": "folderDoc.svg",
})

FILE_EXTENSIONS = verified(FILE_EXTENSIONS)
FILE_NAMES = verified(FILE_NAMES)
FOLDER_NAMES = verified(FOLDER_NAMES)
FOLDER_NAMES_EXPANDED = verified(FOLDER_NAMES_EXPANDED)

APACHE_LICENSE_URL = "https://www.apache.org/licenses/LICENSE-2.0.txt"


def check_map(label: str, mapping: dict[str, str], pattern: re.Pattern[str]) -> None:
    seen: dict[str, str] = {}
    for key, dest in mapping.items():
        if pattern.fullmatch(key) is None:
            raise SystemExit(f"invalid {label} key: {key!r}")
        if dest not in SOURCES and dest not in LOCAL:
            raise SystemExit(f"{label} {key} points at unknown icon {dest}")
        canonical = key.lower()
        if canonical in seen:
            raise SystemExit(f"duplicate {label} after lowercasing: {key} and {seen[canonical]}")
        seen[canonical] = key


def plausible_svg(text: str) -> bool:
    stripped = text.strip()
    if not stripped or len(stripped.encode("utf-8")) > 64 * 1024:
        return False
    if re.search(r"<!DOCTYPE|<!ENTITY", stripped, re.IGNORECASE):
        return False
    return re.match(
        r"^(?:<\?xml[^>]*\?>\s*)?(?:<!--[\s\S]*?-->\s*)*<svg[\s>/]",
        stripped,
        re.IGNORECASE,
    ) is not None


def github_json(path: str):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/{path}",
        headers={"User-Agent": "orca-jetbrains-icons", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def fetch_text(commit: str, rel: str) -> str | None:
    request = urllib.request.Request(
        f"https://raw.githubusercontent.com/{REPO}/{commit}/{rel}",
        headers={"User-Agent": "orca-jetbrains-icons"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def dark_rel(rel: str) -> str:
    path = PurePosixPath(rel)
    return str(path.with_name(f"{path.stem}_dark{path.suffix}"))


def check_svg(text: str, label: str, warnings: list[str]) -> str:
    if not plausible_svg(text):
        raise SystemExit(f"not a usable SVG: {label}")
    tags = {tag.split(":")[-1] for tag in TAG_RE.findall(text)}
    unknown = sorted(tags - ALLOWED_TAGS)
    if unknown:
        warnings.append(f"{label}: Orca will drop <{', '.join(unknown)}>")
    return text


def resolve_commit() -> str:
    """Current master commit; when the GitHub API is rate limited, reuse the one in UPSTREAM."""
    try:
        return github_json("commits/master")["sha"]
    except urllib.error.HTTPError as error:
        upstream = HERE / "UPSTREAM"
        if error.code != 403 or not upstream.exists():
            raise
        commit = upstream.read_text(encoding="utf-8").split("commit")[-1].strip()
        print(f"warning: GitHub API rate limited, using commit {commit} from UPSTREAM")
        return commit


def write_legal_files(commit: str) -> None:
    """Write LICENSE (Apache 2.0) and NOTICE (upstream notice plus a change note)."""
    request = urllib.request.Request(APACHE_LICENSE_URL, headers={"User-Agent": "orca-jetbrains-icons"})
    with urllib.request.urlopen(request, timeout=60) as response:
        (HERE / "LICENSE").write_text(response.read().decode("utf-8"), encoding="utf-8")

    upstream = fetch_text(commit, "NOTICE.txt")
    if upstream is None:
        raise SystemExit(f"missing NOTICE.txt in {REPO}@{commit}")
    left_out = (
        "- Files without a file-level license notice and third-party logos that were\n"
        "  not verified are left out (see UNVERIFIED in build.py).\n"
        if UNVERIFIED
        else ""
    )
    notice = (
        f"{upstream.rstrip()}\n\n"
        f"The icons in this package are copied from https://github.com/{REPO}\n"
        f"at commit {commit} and are licensed under the Apache License 2.0 (see LICENSE).\n"
        "Existing copyright notices are kept in the SVG files.\n\n"
        "Changes:\n"
        "- icons: colors are modified so one icon reads on light and dark\n"
        "  backgrounds (neutral grey, averaged accents, translucent tint fills). Each\n"
        "  modified file carries a comment saying so. See scripts/universal.py.\n"
        f"{left_out}\n"
        "Third-party names and logos remain the property of their owners. Use of any\n"
        "of them here only identifies a file type and implies no endorsement.\n"
    )
    (HERE / "NOTICE").write_text(notice, encoding="utf-8")


def main() -> None:
    check_map("extension", FILE_EXTENSIONS, EXT_RE)
    check_map("file name", FILE_NAMES, NAME_RE)
    check_map("folder", FOLDER_NAMES, NAME_RE)
    check_map("expanded folder", FOLDER_NAMES_EXPANDED, NAME_RE)

    used = set(FILE_EXTENSIONS.values()) | set(FILE_NAMES.values()) | set(FOLDER_NAMES.values())
    used |= set(FOLDER_NAMES_EXPANDED.values()) | {"text.svg", "folder.svg"}
    missing = [name for name in sorted(used) if name not in SOURCES and name not in LOCAL]
    if missing:
        raise SystemExit(f"mapping uses icons that are not copied: {missing}")

    commit = resolve_commit()
    if ICONS.exists():
        shutil.rmtree(ICONS)
    ICONS.mkdir()

    write_legal_files(commit)
    warnings: list[str] = []
    has_dark: dict[str, bool] = {}
    for dest, rel in sorted(SOURCES.items()):
        if dest not in used:
            continue
        light_text = fetch_text(commit, rel)
        if light_text is None:
            raise SystemExit(f"missing in {REPO}@{commit}: {rel}")
        light = check_svg(light_text, dest, warnings)
        (ICONS / dest).write_text(neutralize(light), encoding="utf-8")
        dark_text = fetch_text(commit, dark_rel(rel))
        if dark_text is None:
            has_dark[dest] = False
            continue
        dark = check_svg(dark_text, f"{dest} dark", warnings)
        if 'display="none"' in dark or "display='none'" in dark:
            warnings.append(f"{dest}: dark SVG hides layers Orca would draw; light glyph kept")
            has_dark[dest] = False
            continue
        has_dark[dest] = True
        (ICONS / dest).write_text(merge_universal(light, dark), encoding="utf-8")

    for dest, src in sorted(LOCAL.items()):
        if dest not in used:
            continue
        text = check_svg(src.read_text(encoding="utf-8"), dest, warnings)
        dark_path = src.with_name(f"{src.stem}_dark.svg")
        has_dark[dest] = dark_path.exists()
        if has_dark[dest]:
            dark = check_svg(dark_path.read_text(encoding="utf-8"), f"{dest} dark", warnings)
            text = merge_universal(text, dark)
        (ICONS / dest).write_text(text, encoding="utf-8")

    def paths(mapping: dict[str, str]) -> dict[str, str]:
        return {key: f"icons/{value}" for key, value in mapping.items()}

    theme = {
        "schemaVersion": 1,
        "icons": {"file": "icons/text.svg", "folder": "icons/folder.svg"},
        "fileNames": paths(FILE_NAMES),
        "fileExtensions": paths(FILE_EXTENSIONS),
        "folderNames": paths(FOLDER_NAMES),
        "folderNamesExpanded": paths(FOLDER_NAMES_EXPANDED),
    }
    payload = json.dumps(theme, indent=2, ensure_ascii=False) + "\n"
    size = len(payload.encode("utf-8"))
    mappings = sum(len(value) for value in theme.values() if isinstance(value, dict))
    if size > 64 * 1024:
        raise SystemExit(f"icons/theme.json is {size} bytes; Orca allows 65536")
    if mappings > 512:
        raise SystemExit(f"{mappings} mappings; Orca allows 512")
    (ICONS / "theme.json").write_text(payload, encoding="utf-8")
    print(f"theme: {mappings} mappings, {size} bytes")

    manifest_path = HERE / "orca-plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["description"] = (
        "An unofficial pack of JetBrains New UI file and folder icons, not made or supported by JetBrains. "
        "One set of icons reads well in both light and dark themes and covers more than 300 files and folders, "
        "from Go, Rust and Python to TypeScript tooling and .NET projects."
    )
    manifest["contributes"]["iconThemes"] = [
        {"id": "jetbrains-icons-universal", "title": "JetBrains Icons Universal", "path": "icons/theme.json"},
    ]
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (HERE / "UPSTREAM").write_text(
        f"https://github.com/{REPO}\ncommit {commit}\n",
        encoding="utf-8",
    )

    dark_count = sum(has_dark.values())
    print(f"commit: {commit}")
    print(f"icons: {len(has_dark)}, with dark twin: {dark_count}")
    print(f"shared (no dark twin): {len(has_dark) - dark_count}")
    for warning in warnings:
        print(f"warning: {warning}")


if __name__ == "__main__":
    main()
