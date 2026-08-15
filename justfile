set minimum-version := "1.56.0"

[windows]
set shell := ["pwsh", "-NoProfile", "-CommandWithArgs"]

set default-list
set lazy

export template_repository := justfile_directory()
uv := require("uv")
uvx := require("uvx")
git := require("git")
gh := require("gh")
pwsh := require("pwsh")

# 在 main 上创建模板版本提交和 annotated tag，并整体原子推送到 origin
[confirm("确认在 main 上创建模板版本提交和 annotated tag，并整体原子推送到 origin？")]
[group("release")]
bump:
    {{ assert(uvx != "") }}{{ assert(git != "") }}{{ if shell("git branch --show-current") == "main" { "" } else { error("bump 只能在 main 分支执行") } }}uvx --from 'commitizen>=4.16,<5' cz bump --yes
    git push --atomic --follow-tags origin HEAD

# 生成项目（application 同时生成 lock）、创建初始提交并发布到 GitHub；质量检查由首次 push 后的 CI 执行
[arg("kind", pattern='application|cli|library')]
[arg("name", pattern='[A-Za-z0-9](?:[A-Za-z0-9._-]{0,98}[A-Za-z0-9])?')]
[arg("python_version", pattern='3\.(?:1[1-9]|[2-9][0-9])')]
[arg("visibility", pattern='public|private')]
[arg("owner", long="owner", help="GitHub 仓库所有者；省略时使用 gh 当前登录账号")]
[arg("module", long="module", help="Python import package name；省略时从仓库名派生")]
[arg("parent", long="parent", help="项目父目录；相对路径以模板仓库根目录为基准")]
[group("template")]
[script("pwsh", "-NoProfile", "-File")]
new $name $visibility="public" $kind="cli" $python_version="3.11" $module="" $owner="" $parent=(justfile_directory() / ".."):
    {{ assert(uv != "") }}{{ assert(uvx != "") }}{{ assert(git != "") }}{{ assert(gh != "") }}{{ assert(pwsh != "") }}if ($PSVersionTable.PSVersion -lt [Version]"7.4") { throw "just new 需要 PowerShell 7.4 或更高版本；当前版本：$($PSVersionTable.PSVersion)" }
    $ErrorActionPreference = "Stop"
    $PSNativeCommandUseErrorActionPreference = $true
    $parent_path = Resolve-Path -LiteralPath $env:parent -ErrorAction SilentlyContinue; if ($null -eq $parent_path -or -not (Test-Path -LiteralPath $parent_path -PathType Container)) { throw "父目录不存在或不是目录：$env:parent" }; $target = Join-Path -Path $parent_path -ChildPath $env:name; if (Test-Path -LiteralPath $target) { throw "目标目录已存在：$target" }
    $module_name = [string]$env:module; if ([string]::IsNullOrWhiteSpace($module_name)) { $module_name = $env:name.ToLowerInvariant().Replace("-", "_").Replace(".", "_") } else { $module_name = $module_name.Trim() }
    $repo_owner = [string]$env:owner; if (-not [string]::IsNullOrWhiteSpace($repo_owner)) { $repo_owner = $repo_owner.Trim(); if ($repo_owner -notmatch '^(?=.{1,39}$)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$') { throw "GitHub 仓库所有者必须使用 1 到 39 位字母、数字或单个横杠，且横杠不能位于开头、结尾或连续出现。" } }
    $template_repository = [string]$env:template_repository
    $template_source = & {
        $PSNativeCommandUseErrorActionPreference = $false
        $template_root = [IO.Path]::GetFullPath($template_repository)
        $repository_root = [string](git -C $template_root rev-parse --show-toplevel 2>$null)
        $repository_status = $LASTEXITCODE
        if ($repository_status -ne 0 -or [string]::IsNullOrWhiteSpace($repository_root)) { throw "justfile 所在目录不是可用的 Git 仓库：$template_root" }
        $git_root = [IO.Path]::GetFullPath($repository_root.Trim())
        if ($git_root -ne $template_root) { throw "justfile 必须位于模板 Git 仓库根目录。" }
        $origin = [string](git -C $template_root remote get-url origin 2>$null)
        $origin_status = $LASTEXITCODE
        if ($origin_status -ne 0 -or [string]::IsNullOrWhiteSpace($origin)) { throw "模板仓库缺少 fetch origin；请先为 justfile 所在仓库配置持久的 GitHub origin。" }
        $origin = $origin.Trim()
        $owner = $null
        $repository = $null
        if ($origin -match '^https://github\.com/(?<owner>[^/\s]+)/(?<repo>[^/\s]+?)(?:\.git)?/?$') { $owner = $Matches.owner; $repository = $Matches.repo } elseif ($origin -match '^git@github\.com:(?<owner>[^/\s]+)/(?<repo>[^/\s]+?)(?:\.git)?$') { $owner = $Matches.owner; $repository = $Matches.repo } elseif ($origin -match '^ssh://git@github\.com/(?<owner>[^/\s]+)/(?<repo>[^/\s]+?)(?:\.git)?/?$') { $owner = $Matches.owner; $repository = $Matches.repo } else { throw "模板仓库 fetch origin 必须是受支持的持久 github.com HTTPS 或 SSH URL：$origin" }
        if ($owner -notmatch '^(?=.{1,39}$)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$' -or $repository -notmatch '^(?=.{1,100}$)[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$') { throw "模板仓库 fetch origin 包含无效的 GitHub owner 或仓库名：$origin" }
        $source = "https://github.com/$owner/$repository.git"
        $env:GIT_TERMINAL_PROMPT = "0"
        git ls-remote $source HEAD 2>$null | Out-Null
        $remote_status = $LASTEXITCODE
        if ($remote_status -ne 0) { throw "无法访问模板仓库的规范化 HTTPS 来源：$source" }
        $source
    }
    if ([string]::IsNullOrWhiteSpace($repo_owner)) { $repo_owner = & { $PSNativeCommandUseErrorActionPreference = $false; $login = [string](gh api user --jq ".login"); $login_status = $LASTEXITCODE; if ($login_status -ne 0 -or [string]::IsNullOrWhiteSpace($login)) { throw "无法从 GitHub CLI 读取当前登录账号；请先运行 gh auth login，或通过 --owner 指定仓库所有者。" }; $login.Trim() }; if ($repo_owner -notmatch '^(?=.{1,39}$)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$') { throw "GitHub 仓库所有者必须使用 1 到 39 位字母、数字或单个横杠，且横杠不能位于开头、结尾或连续出现。" } }
    $author_name, $author_email = & { $PSNativeCommandUseErrorActionPreference = $false; $git_directory = Join-Path -Path $target -ChildPath ".git"; $name = [string](git --git-dir $git_directory config --get user.name); $name_status = $LASTEXITCODE; if ($name_status -ne 0 -or [string]::IsNullOrWhiteSpace($name)) { throw "目标路径未配置 Git user.name：$target" }; $email = [string](git --git-dir $git_directory config --get user.email); $email_status = $LASTEXITCODE; if ($email_status -ne 0 -or [string]::IsNullOrWhiteSpace($email)) { throw "目标路径未配置 Git user.email：$target" }; $name.Trim(); $email.Trim() }
    uvx --from "copier>=9.17,<10" copier copy --defaults --data ("project_kind=" + $env:kind) --data ("python_version=" + $env:python_version) --data ("repo_owner=" + $repo_owner) --data ("repo_name=" + $env:name) --data ("module_name=" + $module_name) --data ("author_name=" + $author_name) --data ("author_email=" + $author_email) $template_source $target
    if ($env:kind -eq "application") { uv lock --project $target }
    git -C (Join-Path -Path (Resolve-Path -LiteralPath $env:parent) -ChildPath $env:name) init -b main
    git -C (Join-Path -Path (Resolve-Path -LiteralPath $env:parent) -ChildPath $env:name) add .
    git -C (Join-Path -Path (Resolve-Path -LiteralPath $env:parent) -ChildPath $env:name) commit -m "chore: initialize repository"
    gh repo create ($repo_owner + "/" + $env:name) ("--" + $env:visibility) --source (Join-Path -Path (Resolve-Path -LiteralPath $env:parent) -ChildPath $env:name) --remote origin --push

# 运行模板测试
[group("quality")]
test:
    {{ assert(uv != "") }}uv run pytest

# 快速运行不调用 Copier、Git、Just 或生成项目工具链的契约测试
[group("quality")]
test-fast:
    {{ assert(uv != "") }}uv run pytest -m "not integration"

# 检查 Ruff lint 和格式
[group("quality")]
lint:
    {{ assert(uv != "") }}uv run ruff check .
    uv run ruff format --check .

# 应用 Ruff 可修复规则和格式化
[group("quality")]
format:
    {{ assert(uv != "") }}uv run ruff check --fix .
    uv run ruff format .

# 运行 BasedPyright 类型检查
[group("quality")]
check:
    {{ assert(uv != "") }}uv run basedpyright

# 刷新模板控制仓库的 uv lock
[group("maintenance")]
lock:
    {{ assert(uv != "") }}uv lock
