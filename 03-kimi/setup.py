"""Setup script for plugman."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="plugman",
    version="0.1.0",
    author="Plugman Team",
    author_email="",
    description="A local plugin manager with dependency resolution and isolated loading",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourname/plugman",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: System :: Systems Administration",
    ],
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "plugman=plugman.cli.main:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
