"""
Central configuration. Reads from environment (.env loaded via python-dotenv
in main.py). Keeping this as one module means swapping an OCR MCP server is
a config change, not a code change in the agent graph.
"""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class MCPServerConfig:
    name: str
    command: str
    args: list[str]
    env: dict[str, str]
    tool_name: str
    # how the image argument is passed: "file_path" or "base64"
    input_mode: str


def _gemini_server() -> MCPServerConfig:
    mcp_dir = os.environ.get("GEMINI_OCR_MCP_DIR", "")
    return MCPServerConfig(
        name="gemini-ocr-mcp",
        command="uv",
        args=["--directory", mcp_dir, "run", "gemini-ocr-mcp.py"],
        env={
            "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", ""),
            "GEMINI_MODEL": os.environ.get("GEMINI_MODEL", "gemini-3.6-flash"),
        },
        tool_name="ocr_image_file",
        input_mode="file_path",
    )


def _tesseract_server() -> MCPServerConfig:
    return MCPServerConfig(
        name="mcp-ocr",
        command="python",
        args=["-m", "mcp_ocr"],
        env={},
        tool_name="perform_ocr",
        input_mode="file_path",
    )


class Settings:
    def __init__(self) -> None:
        self.app_env = os.environ.get("APP_ENV", "local")
        self.max_upload_mb = int(os.environ.get("MAX_UPLOAD_MB", "15"))
        self.max_retries = int(os.environ.get("MAX_RETRIES", "2"))
        self.job_result_ttl_minutes = int(
            os.environ.get("JOB_RESULT_TTL_MINUTES", "60")
        )
        self.fallback_enabled = os.environ.get(
            "FALLBACK_ENABLED", "true"
        ).lower() == "true"

        self.primary_server = _gemini_server()
        self.fallback_server = _tesseract_server()


settings = Settings()
