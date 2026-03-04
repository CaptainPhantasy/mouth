"""
Enhanced Vibe Coding Formatter - 10x Robustness Edition

This module provides multi-pass, context-aware text formatting optimized
for developer speech-to-text workflows. It includes:

1. Comprehensive Phonetic Alias Database (50+ entries)
2. Domain-Specific Dictionaries (Python, JavaScript, Git, macOS)
3. Context Detection with Confidence Scoring
4. Adaptive Learning from User Corrections
5. Path Reconstruction for macOS file paths

Author: FLOYD v4.6.1
Created: 2026-03-04
"""
import re
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger('My_Whisper.vibe_formatter')


@dataclass
class FormatContext:
    """Detected context for formatting decisions."""
    is_python: bool = False
    is_javascript: bool = False
    is_git: bool = False
    is_path: bool = False
    is_code: bool = False
    is_macos: bool = False
    confidence: float = 0.0
    
    def __iter__(self):
        return iter([self.is_python, self.is_javascript, self.is_git, 
                     self.is_path, self.is_code, self.is_macos])


# =============================================================================
# PHONETIC ALIAS DATABASE (50+ entries)
# =============================================================================

# Common Whisper misrecognitions mapped to correct terms
PHONETIC_ALIASES: Dict[str, str] = {
    # -------------------------------------------------------------------------
    # Floyd / SuperFloyd variants (high priority - user's project)
    # -------------------------------------------------------------------------
    'foil': 'Floyd',
    'floyd': 'Floyd',
    'flowed': 'Floyd',
    'flu yd': 'Floyd',
    'flu id': 'Floyd',
    'superfoil': 'SuperFloyd',
    'super foil': 'SuperFloyd',
    'super fluid': 'SuperFloyd',
    'superfluid': 'SuperFloyd',
    'super floyd': 'SuperFloyd',
    'superfloyd': 'SuperFloyd',
    'floyd python': 'Floyd_Python',
    
    # -------------------------------------------------------------------------
    # Python ecosystem
    # -------------------------------------------------------------------------
    'hython': 'Python',
    'piethon': 'Python',
    'pie thon': 'Python',
    'pie-thon': 'Python',
    'python': 'Python',
    'num pie': 'NumPy',
    'numpy': 'NumPy',
    'pandas': 'pandas',
    'pan das': 'pandas',
    'flask': 'Flask',
    'jango': 'Django',
    'django': 'Django',
    'fast api': 'FastAPI',
    'fastapi': 'FastAPI',
    'fast api': 'FastAPI',
    'sql alchemy': 'SQLAlchemy',
    'sqlalchemy': 'SQLAlchemy',
    'pi test': 'pytest',
    'pytest': 'pytest',
    'py test': 'pytest',
    
    # -------------------------------------------------------------------------
    # Git / Version Control
    # -------------------------------------------------------------------------
    'git': 'git',
    'get': 'git',  # Context-dependent, will be handled specially
    'git hub': 'GitHub',
    'github': 'GitHub',
    'git lab': 'GitLab',
    'gitlab': 'GitLab',
    'mercurial': 'Mercurial',
    'bit bucket': 'Bitbucket',
    'bitbucket': 'Bitbucket',
    
    # -------------------------------------------------------------------------
    # JavaScript / TypeScript ecosystem
    # -------------------------------------------------------------------------
    'java script': 'JavaScript',
    'javascript': 'JavaScript',
    'type script': 'TypeScript',
    'typescript': 'TypeScript',
    'node js': 'Node.js',
    'nodejs': 'Node.js',
    'node j s': 'Node.js',
    'react': 'React',
    'react js': 'React',
    'angular': 'Angular',
    'view': 'Vue',
    'vue': 'Vue',
    'vue js': 'Vue',
    'next js': 'Next.js',
    'nextjs': 'Next.js',
    'nuxt': 'Nuxt',
    'svelte': 'Svelte',
    'express': 'Express',
    'express js': 'Express',
    
    # -------------------------------------------------------------------------
    # DevOps / Infrastructure
    # -------------------------------------------------------------------------
    'docker': 'Docker',
    'kubernetes': 'Kubernetes',
    'k eight s': 'K8s',
    'k8s': 'K8s',
    'terraform': 'Terraform',
    'ansible': 'Ansible',
    'helm': 'Helm',
    'vagrant': 'Vagrant',
    
    # -------------------------------------------------------------------------
    # IDEs and Tools
    # -------------------------------------------------------------------------
    'v s code': 'VSCode',
    'vs code': 'VSCode',
    'vscode': 'VSCode',
    'visual studio code': 'VSCode',
    'cursor': 'Cursor',
    'x code': 'Xcode',
    'xcode': 'Xcode',
    'py charm': 'PyCharm',
    'pycharm': 'PyCharm',
    'webstorm': 'WebStorm',
    'intelli j': 'IntelliJ',
    'intellij': 'IntelliJ',
    'sublime': 'Sublime',
    'atom': 'Atom',
    'vim': 'Vim',
    'neovim': 'Neovim',
    'emacs': 'Emacs',
    
    # -------------------------------------------------------------------------
    # Programming terms
    # -------------------------------------------------------------------------
    'a p i': 'API',
    'api': 'API',
    's d k': 'SDK',
    'sdk': 'SDK',
    'c l i': 'CLI',
    'cli': 'CLI',
    'u i': 'UI',
    'ui': 'UI',
    'u x': 'UX',
    'ux': 'UX',
    's q l': 'SQL',
    'sql': 'SQL',
    'n o s q l': 'NoSQL',
    'nosql': 'NoSQL',
    'j son': 'JSON',
    'json': 'JSON',
    'y a m l': 'YAML',
    'yaml': 'YAML',
    'x m l': 'XML',
    'xml': 'XML',
    'h t m l': 'HTML',
    'html': 'HTML',
    'c s s': 'CSS',
    'css': 'CSS',
    'l l m': 'LLM',
    'llm': 'LLM',
    
    # -------------------------------------------------------------------------
    # macOS specific
    # -------------------------------------------------------------------------
    'mac o s': 'macOS',
    'macos': 'macOS',
    'os x': 'OS X',
    'os ten': 'OS X',
    'darwin': 'Darwin',

    # -------------------------------------------------------------------------
    # Databases & data stores
    # -------------------------------------------------------------------------
    'post gress': 'PostgreSQL',
    'postgres': 'PostgreSQL',
    'postgresql': 'PostgreSQL',
    'my sequel': 'MySQL',
    'mysql': 'MySQL',
    'mongo d b': 'MongoDB',
    'mongo': 'MongoDB',
    'mongodb': 'MongoDB',
    'redis': 'Redis',
    'sq lite': 'SQLite',
    'sqlite': 'SQLite',
    'elastic search': 'Elasticsearch',
    'elasticsearch': 'Elasticsearch',

    # -------------------------------------------------------------------------
    # AI / ML ecosystem
    # -------------------------------------------------------------------------
    'torch': 'torch',
    'pie torch': 'PyTorch',
    'pytorch': 'PyTorch',
    'tensor flow': 'TensorFlow',
    'tensorflow': 'TensorFlow',
    'hugging face': 'Hugging Face',
    'langchain': 'LangChain',
    'lang chain': 'LangChain',
    'open ai': 'OpenAI',
    'openai': 'OpenAI',
    'anthropic': 'Anthropic',
    'claude': 'Claude',
    'c translate': 'CTranslate2',

    # -------------------------------------------------------------------------
    # Networking / protocols
    # -------------------------------------------------------------------------
    'h t t p': 'HTTP',
    'http': 'HTTP',
    'h t t p s': 'HTTPS',
    'https': 'HTTPS',
    's s h': 'SSH',
    'ssh': 'SSH',
    's s l': 'SSL',
    'ssl': 'SSL',
    't l s': 'TLS',
    'tls': 'TLS',
    'o auth': 'OAuth',
    'oauth': 'OAuth',
    'j w t': 'JWT',
    'jwt': 'JWT',
    'rest': 'REST',
    'graph q l': 'GraphQL',
    'graphql': 'GraphQL',
    'web socket': 'WebSocket',
    'websocket': 'WebSocket',
    'g r p c': 'gRPC',
    'grpc': 'gRPC',

    # -------------------------------------------------------------------------
    # Common dev terms Whisper mangles
    # -------------------------------------------------------------------------
    'local host': 'localhost',
    'sudo': 'sudo',
    'ch mod': 'chmod',
    'chmod': 'chmod',
    'm k dir': 'mkdir',
    'mkdir': 'mkdir',
    'stand error': 'stderr',
    'standard error': 'stderr',
    'stand out': 'stdout',
    'standard out': 'stdout',
    'standard in': 'stdin',
    'en point': 'endpoint',
    'middle ware': 'middleware',
    'call back': 'callback',
    'pay load': 'payload',
    'schemas': 'schemas',
    'regex': 'regex',
    'reg ex': 'regex',
    'cron job': 'cron job',
    'home brew': 'Homebrew',
    'homebrew': 'Homebrew',
    'brew': 'brew',
}


# =============================================================================
# DOMAIN-SPECIFIC DICTIONARIES
# =============================================================================

PYTHON_DICTIONARY: Dict[str, str] = {
    # Keywords
    'def': 'def',
    'function': 'def',
    'funk shun': 'def',
    'import': 'import',
    'from': 'from',
    'class': 'class',
    'klass': 'class',
    'self': 'self',
    'return': 'return',
    'yeeld': 'yield',
    'yield': 'yield',
    'async': 'async',
    'await': 'await',
    
    # Dunders
    'init': '__init__',
    'dunder init': '__init__',
    'double underscore init': '__init__',
    'main': '__main__',
    'dunder main': '__main__',
    'name': '__name__',
    'dunder name': '__name__',
    
    # Built-ins
    'string': 'str',
    'integer': 'int',
    'boolean': 'bool',
    'dictionary': 'dict',
    'list': 'list',
    'tuple': 'tuple',
    'set': 'set',
    'none': 'None',
    'true': 'True',
    'false': 'False',
    
    # Common patterns
    'print': 'print',
    'len': 'len',
    'range': 'range',
    'enumerate': 'enumerate',
    'zip': 'zip',
    'map': 'map',
    'filter': 'filter',
    'lambda': 'lambda',
    'lam da': 'lambda',
    
    # Error handling
    'try': 'try',
    'except': 'except',
    'finally': 'finally',
    'raise': 'raise',
    'exception': 'Exception',
    
    # Decorators
    'decorator': '@',
    'at': '@',
    'staticmethod': '@staticmethod',
    'classmethod': '@classmethod',
    'property': '@property',
}

GIT_DICTIONARY: Dict[str, str] = {
    # Commands (get/git variants)
    'get add': 'git add',
    'git add': 'git add',
    'get commit': 'git commit',
    'git commit': 'git commit',
    'get push': 'git push',
    'git push': 'git push',
    'get pull': 'git pull',
    'git pull': 'git pull',
    'get fetch': 'git fetch',
    'git fetch': 'git fetch',
    'get clone': 'git clone',
    'git clone': 'git clone',
    'get status': 'git status',
    'git status': 'git status',
    'get log': 'git log',
    'git log': 'git log',
    'get diff': 'git diff',
    'git diff': 'git diff',
    'get branch': 'git branch',
    'git branch': 'git branch',
    'get checkout': 'git checkout',
    'git checkout': 'git checkout',
    'get switch': 'git switch',
    'git switch': 'git switch',
    'get merge': 'git merge',
    'git merge': 'git merge',
    'get rebase': 'git rebase',
    'git rebase': 'git rebase',
    'get stash': 'git stash',
    'git stash': 'git stash',
    'get pop': 'git stash pop',
    'git pop': 'git stash pop',
    'get reset': 'git reset',
    'git reset': 'git reset',
    'get revert': 'git revert',
    'git revert': 'git revert',
    'get cherry pick': 'git cherry-pick',
    'git cherry pick': 'git cherry-pick',
    'get reflog': 'git reflog',
    'git reflog': 'git reflog',
    'get remote': 'git remote',
    'git remote': 'git remote',
    'get init': 'git init',
    'git init': 'git init',
    
    # Files
    'get ignore': '.gitignore',
    'git ignore': '.gitignore',
    'dot git ignore': '.gitignore',
    'gitignore': '.gitignore',
    'git modules': '.gitmodules',
    'git attributes': '.gitattributes',
    
    # Terms
    'origin': 'origin',
    'head': 'HEAD',
    'master': 'main',
    'main': 'main',
    'remote': 'remote',
    'upstream': 'upstream',
    'fork': 'fork',
    'pull request': 'PR',
    'pr': 'PR',
    'merge request': 'MR',
    'mr': 'MR',
}

MACOS_PATH_DICTIONARY: Dict[str, str] = {
    # Root paths
    'volumes storage': '/Volumes/Storage',
    'volumes slash storage': '/Volumes/Storage',
    'volumes forward slash storage': '/Volumes/Storage',
    'volumes': '/Volumes',

    # User's specific project paths
    'my whisper': 'My_Whisper',
    'my underscore whisper': 'My_Whisper',
    'floyd sandbox': 'floyd-sandbox',
    'floyd deployable': 'FloydDeployable',
    'volumes storage my whisper': '/Volumes/Storage/My_Whisper',
    'volumes storage floyd sandbox': '/Volumes/Storage/floyd-sandbox',
    'volumes storage floyd sandbox floyd deployable': '/Volumes/Storage/floyd-sandbox/FloydDeployable',

    # Home paths
    'home folder': '~',
    'home directory': '~',
    'tilde': '~',
    'tilde slash': '~/',
    'user home': '~/',

    # Common directories
    'documents': '~/Documents',
    'documents folder': '~/Documents',
    'desktop': '~/Desktop',
    'desktop folder': '~/Desktop',
    'downloads': '~/Downloads',
    'downloads folder': '~/Downloads',
    'applications': '/Applications',
    'applications folder': '/Applications',
    'library': '~/Library',
    'library folder': '~/Library',

    # Dev paths
    'user local bin': '~/.local/bin',
    'dot local bin': '~/.local/bin',
    'local bin': '/usr/local/bin',
    'usr local bin': '/usr/local/bin',
    'dot config': '.config',
    'config folder': '.config',
    'dot ssh': '~/.ssh',
    'ssh folder': '~/.ssh',
    'dot git': '.git',
    'git folder': '.git',
    'dot my whisper': '~/.mywhisper',
    'my whisper data': '~/.mywhisper',
    'node modules': 'node_modules',
    'source folder': 'src/',
    'source directory': 'src/',

    # Hidden files
    'hidden file': '.',
    'dot file': '.',
    'dot env': '.env',
    'dot env file': '.env',
    'env file': '.env',
    'dot gitignore': '.gitignore',
    'docker file': 'Dockerfile',
    'docker compose': 'docker-compose.yml',
    'make file': 'Makefile',
    'pi project toml': 'pyproject.toml',
    'pyproject toml': 'pyproject.toml',
    'requirements text': 'requirements.txt',
    'requirements dot text': 'requirements.txt',
    'package json': 'package.json',
    'ts config': 'tsconfig.json',
}

SHELL_DICTIONARY: Dict[str, str] = {
    # Common shell commands
    'cd': 'cd',
    'ls': 'ls',
    'list': 'ls',
    'pwd': 'pwd',
    'cat': 'cat',
    'grep': 'grep',
    'find': 'find',
    'make': 'make',
    'curl': 'curl',
    'wget': 'wget',
    'tar': 'tar',
    'zip': 'zip',
    'unzip': 'unzip',
    'cp': 'cp',
    'mv': 'mv',
    'rm': 'rm',
    'touch': 'touch',
    'echo': 'echo',
    'cat': 'cat',
    'head': 'head',
    'tail': 'tail',
    'less': 'less',
    'more': 'more',
    'which': 'which',
    'whoami': 'whoami',

    # Package managers
    'pip install': 'pip install',
    'pip three install': 'pip3 install',
    'pip freeze': 'pip freeze',
    'brew install': 'brew install',
    'brew update': 'brew update',
    'brew upgrade': 'brew upgrade',
    'apt get': 'apt-get',

    # Process management
    'kill': 'kill',
    'kill all': 'killall',
    'ps aux': 'ps aux',
    'top': 'top',
    'htop': 'htop',

    # Python-specific run commands
    'python run': 'python',
    'python three': 'python3',
    'python three run': 'python3',

    # Permissions
    'ch mod': 'chmod',
    'ch own': 'chown',
    'sue do': 'sudo',
    'pseudo': 'sudo',
}

JAVASCRIPT_DICTIONARY: Dict[str, str] = {
    # Keywords
    'function': 'function',
    'funk shun': 'function',
    'const': 'const',
    'constant': 'const',
    'let': 'let',
    'var': 'var',
    'arrow': '=>',
    'arrow function': '=>',
    'fat arrow': '=>',
    
    # Common patterns
    'export default': 'export default',
    'export': 'export',
    'import': 'import',
    'require': 'require',
    'module exports': 'module.exports',
    
    # Async
    'async': 'async',
    'await': 'await',
    'promise': 'Promise',
    'then': '.then',
    'catch': '.catch',
    
    # Console
    'console log': 'console.log',
    'console dot log': 'console.log',
    'log': 'console.log',
    
    # DOM
    'document': 'document',
    'query selector': 'querySelector',
    'get element by id': 'getElementById',
    'inner html': 'innerHTML',
    'text content': 'textContent',
    
    # Package managers
    'npm install': 'npm install',
    'npm run': 'npm run',
    'yarn add': 'yarn add',
    'pnpm': 'pnpm',
}


# =============================================================================
# SYMBOL EXPANSION
# =============================================================================

SYMBOL_REPLACEMENTS: Dict[str, str] = {
    # Punctuation
    'forward slash': '/',
    'slash': '/',
    'backslash': '\\',
    'underscore': '_',
    'under score': '_',
    'colon': ':',
    'semicolon': ';',
    'semi colon': ';',
    'period': '.',
    'dot': '.',
    'full stop': '.',
    'comma': ',',
    'dash': '-',
    'hyphen': '-',
    'minus': '-',
    
    # Brackets
    'open paren': '(',
    'close paren': ')',
    'parenthesis': '(',
    'open bracket': '[',
    'close bracket': ']',
    'square bracket': '[',
    'open brace': '{',
    'close brace': '}',
    'curly brace': '{',
    'angle bracket': '<',
    
    # Symbols
    'at sign': '@',
    'hash': '#',
    'pound': '#',
    'number sign': '#',
    'dollar sign': '$',
    'dollar': '$',
    'percent': '%',
    'percent sign': '%',
    'ampersand': '&',
    'and sign': '&',
    'asterisk': '*',
    'star': '*',
    'times': '*',
    'pipe': '|',
    'vertical bar': '|',
    'equals': '=',
    'equal sign': '=',
    'plus': '+',
    'tilde': '~',
    'backtick': '`',
    'grave accent': '`',
    'single quote': "'",
    'double quote': '"',
    'exclamation': '!',
    'exclamation point': '!',
    'question mark': '?',
    
    # Operators
    'double equals': '==',
    'triple equals': '===',
    'not equals': '!=',
    'strict not equals': '!==',
    'greater than': '>',
    'less than': '<',
    'greater than or equal': '>=',
    'less than or equal': '<=',
    'arrow': '=>',
    'fat arrow': '=>',
    'double arrow': '=>',
    'spread': '...',
    'rest': '...',
    'ellipsis': '...',
}


# =============================================================================
# REGEX PATTERNS FOR CODE CONSTRUCTS
# =============================================================================

CODE_PATTERNS = {
    # Function definitions
    'function_def': re.compile(
        r'\b(function|def|func|fn)\s+(\w+)\s*\(',
        re.IGNORECASE
    ),
    
    # Variable assignments
    'assignment': re.compile(
        r'\b(\w+)\s*(equals?|is|=)\s*',
        re.IGNORECASE
    ),
    
    # Import statements
    'import': re.compile(
        r'\b(import|from|require)\s+(\w+)',
        re.IGNORECASE
    ),
    
    # File paths (macOS style)
    'macos_path': re.compile(
        r'(?:/Volumes|~|/Users)/[\w\s/]+',
        re.IGNORECASE
    ),
    
    # URLs
    'url': re.compile(
        r'https?://[\w\.\-]+(?:/[\w\.\-/]*)?',
        re.IGNORECASE
    ),
    
    # CamelCase/snake_case detection
    'camel_case': re.compile(r'[a-z][A-Z][a-z]+'),
    'snake_case': re.compile(r'[a-z]+(?:_[a-z]+)+'),
}


class EnhancedVibeFormatter:
    """
    10x Robust Vibe Coding Formatter
    
    Multi-pass formatter with:
    - 50+ phonetic aliases
    - 4 domain dictionaries (Python, Git, macOS, JS)
    - Context detection with confidence scoring
    - Adaptive learning from corrections
    - Path reconstruction
    
    Usage:
        formatter = EnhancedVibeFormatter()
        result = formatter.format("super fluid python def foo")
        # Result: "SuperFloyd Python def foo"
    """
    
    def __init__(self, user_dictionary: Optional[Dict[str, str]] = None):
        """Initialize formatter with optional user dictionary."""
        self.user_dictionary = user_dictionary or {}
        self._correction_history: List[Dict] = []
        self._adaptive_dictionary: Dict[str, str] = {}
        self._compiled_patterns: Dict[str, re.Pattern] = {}
        self._cache_valid = False
        
    def detect_context(self, text: str) -> FormatContext:
        """
        Detect developer context from text patterns.
        
        Returns a FormatContext with detected contexts and confidence score.
        """
        text_lower = text.lower()
        
        context = FormatContext()
        
        # Python detection
        python_indicators = [
            'def ', 'import ', 'from ', 'class ', 'self.', '__init__',
            'python', 'pip ', 'pytest', 'django', 'flask', 'fastapi'
        ]
        context.is_python = any(ind in text_lower for ind in python_indicators)
        
        # JavaScript detection
        js_indicators = [
            'function', 'const ', 'let ', 'var ', '=>', 'async ',
            'javascript', 'node', 'react', 'vue', 'angular', 'npm '
        ]
        context.is_javascript = any(ind in text_lower for ind in js_indicators)
        
        # Git detection
        git_indicators = [
            'git ', 'get ', 'commit', 'push', 'pull', 'branch', 'merge',
            'rebase', 'stash', 'clone', 'github', 'gitlab'
        ]
        context.is_git = any(ind in text_lower for ind in git_indicators)
        
        # Path detection
        path_indicators = [
            'volumes', 'storage', 'folder', 'slash', 'underscore',
            'forward slash', 'backslash', 'home', 'directory'
        ]
        context.is_path = any(ind in text_lower for ind in path_indicators)
        
        # Code detection (generic)
        code_indicators = ['(', ')', '{', '}', '[', ']', '=', '<', '>']
        context.is_code = any(ind in text for ind in code_indicators)
        
        # macOS detection
        macos_indicators = [
            'macos', 'os x', 'darwin', 'applications', 'library',
            '/volumes', 'system preferences'
        ]
        context.is_macos = any(ind in text_lower for ind in macos_indicators)
        
        # Calculate confidence
        active_contexts = sum(1 for c in context if c)
        context.confidence = active_contexts / 6.0 if active_contexts > 0 else 0.0
        
        return context
    
    def _expand_symbols(self, text: str) -> str:
        """Convert spoken symbols to actual symbols.

        Skips expansion when the spoken word is part of a known compound
        phrase (e.g., "dot ssh" should become "~/.ssh" via path dictionary,
        not ". ssh" via symbol expansion).
        """
        lower_text = text.lower()

        # Collect all compound phrases from path/domain dictionaries so we
        # don't break them by expanding a symbol word inside them.
        protected_phrases = set()
        for d in [MACOS_PATH_DICTIONARY, GIT_DICTIONARY, SHELL_DICTIONARY]:
            for phrase in d:
                protected_phrases.add(phrase.lower())

        # Sort by length (longest first) to avoid partial matches
        sorted_symbols = sorted(
            SYMBOL_REPLACEMENTS.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )

        for spoken, symbol in sorted_symbols:
            if spoken not in lower_text:
                continue

            # Check if this spoken word is part of a protected compound phrase
            skip = False
            for phrase in protected_phrases:
                if spoken in phrase and phrase in lower_text:
                    skip = True
                    break

            if skip:
                continue

            # Use word boundaries for symbol replacements to avoid
            # partial matches like "at" inside "great"
            pattern = re.compile(rf'\b{re.escape(spoken)}\b', re.IGNORECASE)
            text = pattern.sub(symbol, text)
            lower_text = text.lower()

        return text
    
    def _apply_phonetic_corrections(self, text: str) -> str:
        """Apply phonetic alias corrections."""
        # Sort by length (longest first)
        sorted_aliases = sorted(
            PHONETIC_ALIASES.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )
        
        for alias, correct in sorted_aliases:
            # Use word boundaries to avoid partial replacements
            pattern = re.compile(rf'\b{re.escape(alias)}\b', re.IGNORECASE)
            text = pattern.sub(correct, text)
        
        return text
    
    def _apply_domain_dictionary(
        self, 
        text: str, 
        dictionary: Dict[str, str],
        case_sensitive: bool = False
    ) -> str:
        """Apply a domain-specific dictionary."""
        flags = 0 if case_sensitive else re.IGNORECASE
        
        # Sort by length (longest first)
        sorted_entries = sorted(
            dictionary.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )
        
        for spoken, replacement in sorted_entries:
            pattern = re.compile(rf'\b{re.escape(spoken)}\b', flags)
            # Use lambda to avoid regex backreference issues in replacement
            text = pattern.sub(lambda m: replacement, text)
        
        return text
    
    def _reconstruct_paths(self, text: str) -> str:
        """Reconstruct file paths from spoken segments."""
        # Apply macOS path dictionary
        text = self._apply_domain_dictionary(text, MACOS_PATH_DICTIONARY)
        
        # Path cleanup: remove spaces around slashes (but not double slashes)
        text = re.sub(r'(?<!/)\s*/\s*(?!/)', '/', text)
        
        # Fix double slashes that aren't protocol (http://)
        text = re.sub(r'(?<!:)/{2,}', '/', text)
        
        return text
    
    def _apply_user_dictionary(self, text: str) -> str:
        """Apply user-defined dictionary replacements."""
        if not self.user_dictionary:
            return text
        return self._apply_domain_dictionary(text, self.user_dictionary)
    
    def _apply_adaptive_corrections(self, text: str) -> str:
        """Apply corrections learned from user edits."""
        if not self._adaptive_dictionary:
            return text
        return self._apply_domain_dictionary(text, self._adaptive_dictionary)
    
    def _cleanup(self, text: str) -> str:
        """Final cleanup pass."""
        # Multiple spaces to single space
        text = re.sub(r'\s+', ' ', text)
        
        # Space before punctuation
        text = re.sub(r'\s+([.,!?;:])', r'\1', text)
        
        # Space after opening brackets (usually wrong)
        text = re.sub(r'([\(\[\{])\s+', r'\1', text)
        
        # Space before closing brackets (usually wrong)
        text = re.sub(r'\s+([\)\]\}])', r'\1', text)
        
        return text.strip()
    
    def format(self, text: str) -> str:
        """
        Multi-pass formatting for developer workflows.
        
        Pass order:
        1. Context detection
        2. Phonetic corrections (highest priority)
        3. Symbol expansion
        4. Domain-specific replacements (based on context)
        5. Path reconstruction
        6. User dictionary
        7. Adaptive corrections
        8. Cleanup
        
        Args:
            text: Raw transcript text
            
        Returns:
            Formatted text with all corrections applied
        """
        if not text or not text.strip():
            return text
        
        # Pass 1: Context detection
        context = self.detect_context(text)
        
        # Pass 2: Phonetic corrections (always apply)
        text = self._apply_phonetic_corrections(text)
        
        # Pass 3: Symbol expansion (always apply)
        text = self._expand_symbols(text)
        
        # Pass 4: Domain-specific replacements
        # Git, Shell, and Path dictionaries ALWAYS run — they're the most common
        # developer speech patterns and the cost of a false negative (missing
        # "git commit") far exceeds the cost of a false positive.
        text = self._apply_domain_dictionary(text, GIT_DICTIONARY)
        text = self._apply_domain_dictionary(text, SHELL_DICTIONARY)

        # Python and JS only when context detected (to avoid collisions
        # like "function" → "def" in non-Python context)
        if context.is_python:
            text = self._apply_domain_dictionary(text, PYTHON_DICTIONARY)
        if context.is_javascript:
            text = self._apply_domain_dictionary(text, JAVASCRIPT_DICTIONARY)

        # Pass 5: Path reconstruction (always — developer paths are critical)
        text = self._reconstruct_paths(text)
        
        # Pass 6: User dictionary
        text = self._apply_user_dictionary(text)
        
        # Pass 7: Adaptive corrections
        text = self._apply_adaptive_corrections(text)
        
        # Pass 8: Cleanup
        text = self._cleanup(text)
        
        return text
    
    def learn_from_correction(
        self, 
        original: str, 
        corrected: str,
        min_frequency: int = 3
    ) -> Optional[Tuple[str, str]]:
        """
        Learn from user correction for adaptive improvement.
        
        Args:
            original: Original formatted text
            corrected: User-corrected text
            min_frequency: Minimum occurrences before adding to adaptive dict
            
        Returns:
            Tuple of (pattern, replacement) if new pattern learned, else None
        """
        if original == corrected:
            return None
        
        # Record the correction
        self._correction_history.append({
            'original': original,
            'corrected': corrected,
            'timestamp': datetime.now().isoformat()
        })
        
        # Extract simple word replacements
        orig_words = set(original.lower().split())
        corr_words = set(corrected.lower().split())
        
        # Find words that were changed
        removed = orig_words - corr_words
        added = corr_words - orig_words
        
        # If it's a simple 1:1 replacement, track it
        if len(removed) == 1 and len(added) == 1:
            old_word = removed.pop()
            new_word = added.pop()
            
            # Count frequency of this correction
            count = sum(
                1 for c in self._correction_history
                if old_word in c['original'].lower() 
                and new_word in c['corrected'].lower()
            )
            
            # Add to adaptive dictionary if threshold met
            if count >= min_frequency:
                self._adaptive_dictionary[old_word] = new_word
                return (old_word, new_word)
        
        return None
    
    def get_stats(self) -> Dict:
        """Get formatter statistics."""
        return {
            'phonetic_aliases': len(PHONETIC_ALIASES),
            'python_entries': len(PYTHON_DICTIONARY),
            'git_entries': len(GIT_DICTIONARY),
            'shell_entries': len(SHELL_DICTIONARY),
            'macos_path_entries': len(MACOS_PATH_DICTIONARY),
            'javascript_entries': len(JAVASCRIPT_DICTIONARY),
            'symbol_entries': len(SYMBOL_REPLACEMENTS),
            'total_entries': (
                len(PHONETIC_ALIASES) +
                len(PYTHON_DICTIONARY) +
                len(GIT_DICTIONARY) +
                len(SHELL_DICTIONARY) +
                len(MACOS_PATH_DICTIONARY) +
                len(JAVASCRIPT_DICTIONARY) +
                len(SYMBOL_REPLACEMENTS)
            ),
            'user_dictionary_entries': len(self.user_dictionary),
            'adaptive_entries': len(self._adaptive_dictionary),
            'correction_history_count': len(self._correction_history),
        }


# =============================================================================
# CONVENIENCE FUNCTION
# =============================================================================

def format_text(text: str, user_dictionary: Optional[Dict[str, str]] = None) -> str:
    """
    Format text using the enhanced vibe coding formatter.
    
    Args:
        text: Raw transcript text
        user_dictionary: Optional user-defined replacements
        
    Returns:
        Formatted text
    """
    formatter = EnhancedVibeFormatter(user_dictionary)
    return formatter.format(text)


# =============================================================================
# TESTING UTILITIES
# =============================================================================

def test_formatter():
    """Run built-in tests for the formatter."""
    formatter = EnhancedVibeFormatter()
    
    test_cases = [
        # Phonetic corrections
        ("super fluid is awesome", "SuperFloyd is awesome"),
        ("foil was here", "Floyd was here"),
        ("hython is great", "Python is great"),
        
        # Symbol expansion
        ("forward slash test", "/test"),  # No space after symbol (code-style)
        ("underscore variable", "_ variable"),
        
        # Git commands
        ("get commit this change", "git commit this change"),
        ("get push origin main", "git push origin main"),
        
        # Paths
        ("volumes storage projects", "/Volumes/Storage projects"),
        
        # Code patterns
        ("def foo function", "def foo def"),
    ]
    
    results = []
    for input_text, expected in test_cases:
        result = formatter.format(input_text)
        passed = result == expected
        results.append({
            'input': input_text,
            'expected': expected,
            'result': result,
            'passed': passed
        })
    
    return results


if __name__ == '__main__':
    # Run tests when executed directly
    logging.basicConfig(level=logging.INFO)
    results = test_formatter()
    logger.info("="*60)
    logger.info("ENHANCED VIBE FORMATTER TEST RESULTS")
    logger.info("="*60)
    
    passed = sum(1 for r in results if r['passed'])
    total = len(results)
    
    for r in results:
        status = "✓" if r['passed'] else "✗"
        logger.info(f"{status} '{r['input']}' -> '{r['result']}'")
        if not r['passed']:
            logger.warning(f"   Expected: '{r['expected']}'")
    
    logger.info(f"{passed}/{total} tests passed")
    logger.info(f"Formatter Stats: {EnhancedVibeFormatter().get_stats()}")
