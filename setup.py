"""
Setup configuration for Bentong Ginger RAG Corpus
"""

from setuptools import setup, find_packages

setup(
    name="bentong-ginger-rag",
    version="0.2.0",
    packages=find_packages(),
    install_requires=[
        line.strip() 
        for line in open('requirements.txt').readlines() 
        if line.strip() and not line.startswith('#')
    ],
    extras_require={
        'dev': [
            'pytest>=7.4.0',
            'pytest-asyncio>=0.21.0',
            'pytest-cov>=4.1.0',
            'black>=23.0.0',
        ]
    },
    python_requires='>=3.8',
    author="Bentong Ginger RAG Team",
    description="A curated retrieval corpus for Bentong ginger research",
    long_description=open('README.md').read(),
    long_description_content_type='text/markdown',
)
