from urllib.request import urlopen
from urllib.error import URLError, HTTPError


def _normalize_repo_url(repo_url: str) -> str:
    repo_url = repo_url.strip().rstrip("/")
    if repo_url.endswith(".git"):
        repo_url = repo_url[:-4]
    return repo_url


def _build_readme_candidates(repo_url: str) -> list[str]:
    """
    将 GitHub 仓库链接转成几个常见 README 原始地址候选。
    例如：
    https://github.com/owner/repo
    ->
    https://raw.githubusercontent.com/owner/repo/main/README.md
    """
    repo_url = _normalize_repo_url(repo_url)

    prefix = "https://github.com/"
    if not repo_url.startswith(prefix):
        raise ValueError("当前只支持 github.com 仓库链接。")

    repo_path = repo_url[len(prefix):]
    parts = repo_path.split("/")

    if len(parts) < 2:
        raise ValueError("GitHub 仓库链接格式不正确。")

    owner, repo = parts[0], parts[1]

    candidates = []
    for branch in ["main", "master"]:
        for filename in ["README.md", "readme.md", "README.MD"]:
            candidates.append(
                f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{filename}"
            )

    return candidates


def fetch_repo_readme(repo_url: str) -> str:
    """
    尝试抓取 GitHub 仓库 README 内容。
    """
    candidates = _build_readme_candidates(repo_url)

    last_error = None

    for url in candidates:
        try:
            with urlopen(url, timeout=10) as response:
                content = response.read().decode("utf-8", errors="ignore").strip()
                if content:
                    return content
        except (HTTPError, URLError, TimeoutError, ValueError) as e:
            last_error = e
            continue

    raise RuntimeError(f"未能成功获取仓库 README。最后一次错误：{last_error}")