import base64
import json
import re
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import os

GITHUB_API_BASE = "https://api.github.com"

def _build_headers(accept: str = "application/vnd.github+json") -> dict:
    headers = {
        "Accept": accept,
        "User-Agent": "ResearchFlow-Copilot",
    }

    github_token = os.getenv("GITHUB_TOKEN", "").strip()
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"

    return headers

def parse_github_repo_url(repo_url: str) -> tuple[str, str]:
    """
    从 GitHub 仓库链接中解析 owner 和 repo。
    例如：
    https://github.com/langchain-ai/langgraph
    -> ("langchain-ai", "langgraph")
    """
    parsed = urlparse(repo_url.strip())
    path_parts = [part for part in parsed.path.split("/") if part]

    if len(path_parts) < 2:
        raise ValueError(f"无法解析 GitHub 仓库链接: {repo_url}")

    owner = path_parts[0]
    repo = path_parts[1]

    # 去掉可能带的 .git
    if repo.endswith(".git"):
        repo = repo[:-4]

    return owner, repo


def _http_get_json(url: str) -> dict:
    req = Request(url, headers=_build_headers("application/vnd.github+json"))
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def _http_get_text(url: str) -> str:
    req = Request(url, headers=_build_headers("application/vnd.github.raw+json"))
    with urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def get_default_branch(owner: str, repo: str) -> str:
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"
    data = _http_get_json(url)
    return data.get("default_branch", "main")


def get_repo_tree(owner: str, repo: str, branch: str) -> list[str]:
    """
    获取仓库的递归目录树（只保留 path 列表）。
    """
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"
    data = _http_get_json(url)

    tree = data.get("tree", [])
    paths = [item["path"] for item in tree if "path" in item]
    return paths


def get_repo_readme(owner: str, repo: str) -> str:
    """
    优先通过 GitHub API 获取 README。
    """
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/readme"
    data = _http_get_json(url)

    content = data.get("content", "")
    encoding = data.get("encoding", "")

    if content and encoding == "base64":
        try:
            return base64.b64decode(content).decode("utf-8", errors="ignore")
        except Exception:
            pass

    download_url = data.get("download_url")
    if download_url:
        return _http_get_text(download_url)

    return ""


def get_file_content(owner: str, repo: str, path: str) -> str:
    """
    通过 contents API 获取指定文件内容。
    """
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}"
    data = _http_get_json(url)

    content = data.get("content", "")
    encoding = data.get("encoding", "")

    if content and encoding == "base64":
        try:
            return base64.b64decode(content).decode("utf-8", errors="ignore")
        except Exception:
            return ""

    download_url = data.get("download_url")
    if download_url:
        try:
            return _http_get_text(download_url)
        except Exception:
            return ""

    return ""


def _pick_dependency_files(paths: list[str]) -> list[str]:
    """
    从仓库目录中挑选依赖文件。
    """
    candidates = []
    target_names = {
        "requirements.txt",
        "pyproject.toml",
        "package.json",
        "Pipfile",
        "environment.yml",
        "environment.yaml",
        "setup.py",
    }

    for path in paths:
        filename = path.split("/")[-1]
        if filename in target_names:
            candidates.append(path)

    return candidates[:5]


def _pick_config_files(paths: list[str]) -> list[str]:
    """
    从仓库目录中挑选关键配置文件。
    """
    candidates = []
    target_names = {
        "Dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        ".env.example",
        ".env.sample",
        "Makefile",
        "README.md",
    }

    for path in paths:
        filename = path.split("/")[-1]
        if filename in target_names:
            candidates.append(path)

    return candidates[:5]


def _format_tree_preview(paths: list[str], max_items: int = 80) -> str:
    """
    对仓库树做一个简洁预览，避免太长。
    """
    if not paths:
        return ""

    selected = paths[:max_items]
    preview = "\n".join(selected)

    if len(paths) > max_items:
        preview += f"\n...（其余 {len(paths) - max_items} 项省略）"

    return preview


def _format_named_file_blocks(file_contents: dict[str, str]) -> str:
    """
    把多个文件内容拼成带标题的文本块。
    """
    blocks = []
    for path, content in file_contents.items():
        blocks.append(f"### FILE: {path}\n{content.strip()}\n")
    return "\n".join(blocks).strip()


def fetch_github_repo_info(repo_url: str) -> dict[str, str]:
    """
    获取 GitHub 仓库分析所需的核心信息：
    - repo_readme
    - repo_tree
    - repo_dependency_text
    - repo_config_text
    """
    owner, repo = parse_github_repo_url(repo_url)
    branch = get_default_branch(owner, repo)

    repo_readme = ""
    repo_tree = ""
    repo_dependency_text = ""
    repo_config_text = ""

    try:
        repo_readme = get_repo_readme(owner, repo)
    except Exception:
        repo_readme = ""

    try:
        paths = get_repo_tree(owner, repo, branch)
        repo_tree = _format_tree_preview(paths)

        dependency_files = _pick_dependency_files(paths)
        config_files = _pick_config_files(paths)

        dependency_map = {}
        for path in dependency_files:
            try:
                dependency_map[path] = get_file_content(owner, repo, path)
            except Exception:
                dependency_map[path] = ""

        config_map = {}
        for path in config_files:
            # README 已单独抓过，避免重复
            if path.lower() == "readme.md":
                continue
            try:
                config_map[path] = get_file_content(owner, repo, path)
            except Exception:
                config_map[path] = ""

        repo_dependency_text = _format_named_file_blocks(dependency_map)
        repo_config_text = _format_named_file_blocks(config_map)

    except Exception:
        repo_tree = ""
        repo_dependency_text = ""
        repo_config_text = ""

    return {
        "repo_readme": repo_readme,
        "repo_tree": repo_tree,
        "repo_dependency_text": repo_dependency_text,
        "repo_config_text": repo_config_text,
    }