#!/usr/bin/env python3
"""Setup script for Tomcat Doctor Analyzer."""

from pathlib import Path
from setuptools import setup, find_packages

# Read the README file
readme_file = Path(__file__).parent.parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="tomcat-doctor-analyzer",
    version="0.1.0",
    description="Production-ready diagnostic and monitoring toolkit for Tomcat environments",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Tomcat Doctor Team",
    author_email="",
    url="https://github.com/hemanthellboy/tomcat-doctor",
    packages=find_packages(exclude=["tests", "tests.*"]),
    python_requires=">=3.9",
    install_requires=[
        # Minimal runtime dependencies - stdlib only for core functionality
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0,<8.0.0",
            "pytest-cov>=4.1.0,<5.0.0",
            "pylint>=3.0.0,<4.0.0",
            "black>=23.0.0,<24.0.0",
            "mypy>=1.5.0,<2.0.0",
        ],
        "monitoring": [
            # Optional monitoring integrations
            # "prometheus-client>=0.17.0,<1.0.0",
        ],
        "alerting": [
            # Optional enhanced alerting
            # "slack-sdk>=3.21.0,<4.0.0",
            # "requests>=2.31.0,<3.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "tomcat-doctor-analyzer=engine:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: System Administrators",
        "Intended Audience :: Developers",
        "Topic :: System :: Monitoring",
        "Topic :: System :: Systems Administration",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: POSIX :: Linux",
    ],
    keywords="tomcat monitoring jvm diagnostics production",
    project_urls={
        "Bug Reports": "https://github.com/hemanthellboy/tomcat-doctor/issues",
        "Source": "https://github.com/hemanthellboy/tomcat-doctor",
        "Documentation": "https://github.com/hemanthellboy/tomcat-doctor/blob/main/README.md",
    },
)
