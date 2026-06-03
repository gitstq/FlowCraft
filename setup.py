from setuptools import setup, find_packages

setup(
    name="flowcraft",
    version="1.0.0",
    description="FlowCraft - Lightweight AI Agent Workflow Orchestration Engine",
    long_description=(
        "A pure Python workflow engine for building and executing "
        "AI agent pipelines. Zero external dependencies - only "
        "Python standard library required."
    ),
    author="FlowCraft Team",
    license="MIT",
    python_requires=">=3.8",
    packages=find_packages(),
    package_data={
        "flowcraft": ["templates/*.yaml"],
    },
    entry_points={
        "console_scripts": [
            "flowcraft=flowcraft_cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
)
