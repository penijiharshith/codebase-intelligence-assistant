import unittest

from app.services.architecture_service import (
    detect_auth_method,
    detect_database,
    detect_framework,
)


def make_chunk(file_path: str, language: str, content: str) -> dict:
    return {
        "file_path": file_path,
        "language": language,
        "content": content,
        "start_line": 1,
        "end_line": len(content.splitlines()) or 1,
    }


class ArchitectureDetectionTests(unittest.TestCase):
    def test_detects_php_backend_from_php_file(self) -> None:
        chunks = [
            make_chunk(
                "index.php",
                "php",
                "<?php require 'database.php'; echo 'Doctor appointments'; ?>",
            )
        ]

        self.assertEqual(detect_framework(chunks, "backend"), "PHP")

    def test_detects_vanilla_frontend_from_browser_files(self) -> None:
        chunks = [
            make_chunk("index.html", "html", "<html><script src='app.js'></script></html>"),
            make_chunk("styles.css", "css", "body { font-family: sans-serif; }"),
            make_chunk(
                "app.js",
                "javascript",
                "document.getElementById('login').addEventListener('click', () => {});",
            ),
        ]

        self.assertEqual(
            detect_framework(chunks, "frontend"),
            "HTML, CSS, JavaScript",
        )

    def test_detects_mysql_from_mysqli_connect(self) -> None:
        chunks = [
            make_chunk(
                "php_pages/database.php",
                "php",
                "<?php $conn = mysqli_connect('localhost', 'user', 'pass', 'db'); ?>",
            )
        ]

        self.assertEqual(detect_database(chunks), "MySQL")

    def test_detects_custom_php_session_auth(self) -> None:
        chunks = [
            make_chunk(
                "index.php",
                "php",
                "<?php session_start(); $_SESSION['doctor_id'] = $doctor_id; ?>",
            )
        ]

        self.assertEqual(
            detect_auth_method(chunks),
            "Custom PHP session-based authentication",
        )

    def test_detects_custom_php_session_auth_from_client_session_storage(self) -> None:
        chunks = [
            make_chunk(
                "index.php",
                "php",
                "<?php require 'php_pages/database.php'; ?>",
            ),
            make_chunk(
                "scripts/patientscript.js",
                "javascript",
                "sessionStorage.setItem('pat_login', true);",
            ),
        ]

        self.assertEqual(
            detect_auth_method(chunks),
            "Custom PHP session-based authentication",
        )

    def test_preserves_existing_framework_detection(self) -> None:
        chunks = [
            make_chunk(
                "backend/app/main.py",
                "python",
                "from fastapi import FastAPI\napp = FastAPI()",
            ),
            make_chunk(
                "frontend/src/App.jsx",
                "javascriptreact",
                "import React, { useEffect } from 'react';",
            ),
        ]

        self.assertEqual(detect_framework(chunks, "backend"), "FastAPI")
        self.assertEqual(detect_framework(chunks, "frontend"), "React")


if __name__ == "__main__":
    unittest.main()
