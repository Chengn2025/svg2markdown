# SVG Mindmap to Markdown Converter

This project contains a Python program that converts an SVG mindmap from `mind.html` into a Markdown file with proper hierarchical structure.

## Features

- **Parses inline SVG mindmap structure** from HTML files
- **Identifies node relationships** through SVG path connections
- **Builds hierarchical tree structure** based on node coordinates and connections
- **Generates two Markdown formats:**
  - Header-based format (using # ## ### headings)
  - List-based format (using indented bullet points)
- **Preserves topic grouping** and maintains parent-child relationships
- **Handles Chinese characters** correctly (UTF-8 encoding)

## Requirements

- Python 3.6 or higher
- Standard library only (no external dependencies)

## Usage

### Basic Usage

Simply run the converter script:

```bash
python3 svg_to_markdown.py
```

The script will:
1. Read the `mind.html` file from the current directory
2. Parse the SVG mindmap structure
3. Build the hierarchical tree
4. Generate two output files:
   - `mindmap.md` - Header-based format
   - `mindmap_list.md` - List-based format

### Advanced Usage

The script supports command-line arguments for more control:

```bash
# Show help
python3 svg_to_markdown.py --help

# Specify input file
python3 svg_to_markdown.py -i input.html

# Specify output file
python3 svg_to_markdown.py -o output.md

# Generate only header format
python3 svg_to_markdown.py --format headers

# Generate only list format
python3 svg_to_markdown.py --format list

# Verbose output
python3 svg_to_markdown.py -v

# Combine options
python3 svg_to_markdown.py -i mind.html -o result.md --format headers -v
```

**Command-line Options:**

- `-i, --input FILE` - Input HTML file (default: mind.html)
- `-o, --output FILE` - Output Markdown file (default: mindmap.md)
- `-f, --format {headers,list,both}` - Output format (default: both)
- `-v, --verbose` - Enable verbose output
- `-h, --help` - Show help message

## File Structure

```
.
├── mind.html              # Input: SVG mindmap HTML file
├── svg_to_markdown.py     # Main converter script
├── mindmap.md             # Output: Header format
├── mindmap_list.md        # Output: List format
└── README.md              # This file
```

## How It Works

### 1. SVG Structure Parsing

The converter uses Python's built-in `xml.etree.ElementTree` module to parse the SVG content:

- **Nodes**: Extracted from `<g class="node">` elements
  - Position: Parsed from `transform="translate(x, y)"` attribute
  - Text: Extracted from `<text class="node-name">` elements
  - Dimensions: Read from `<rect>` elements (width and position)

- **Connections**: Extracted from `<path class="link">` elements
  - Path data format: `M x1 y1 C x2 y2, x3 y3, x4 y4`
  - Start point: `(x1, y1)` - parent node
  - End point: `(x4, y4)` - child node

### 2. Tree Building

The converter builds a hierarchical tree structure:

1. **Node Matching**: Matches path coordinates to nodes by checking if connection points fall within node bounding boxes
2. **Root Detection**: Identifies the root node (node with no parent)
3. **Tree Construction**: Recursively assigns children to each node
4. **Level Assignment**: Calculates depth level for each node

### 3. Markdown Generation

Two output formats are generated:

**Header Format** (`mindmap.md`):
```markdown
# Root Topic
## Main Topic 1
### Subtopic 1.1
#### Detail 1.1.1
## Main Topic 2
```

**List Format** (`mindmap_list.md`):
```markdown
# Root Topic
  - Main Topic 1
    - Subtopic 1.1
      - Detail 1.1.1
  - Main Topic 2
```

## Technical Details

### Node Class

Represents a mindmap node with:
- Position (x, y coordinates)
- Text content
- Color information
- Rectangle dimensions (for connection matching)
- Children list
- Hierarchy level

### SVGMindmapParser Class

Main parser that:
- Extracts nodes and edges from SVG
- Builds tree structure
- Finds closest nodes to connection points
- Handles coordinate matching with tolerance

### MarkdownConverter Class

Converts the tree structure to Markdown:
- Supports both header and list formats
- Maintains proper indentation
- Preserves hierarchy levels

## Example Output

The mindmap for "系统架构设计师/系统分析师公共基础知识" (System Architect/System Analyst Common Basic Knowledge) includes:

- System Planning and Analysis
- System Design
- Structured Development Methodology
- Software Reliability
- Software Requirements Engineering
- Software Development Models
- Software Architecture Design
- And many more topics...

## Troubleshooting

**Issue**: No nodes found
- Check that `mind.html` exists in the current directory
- Verify the SVG content is properly formatted

**Issue**: Tree structure is incorrect
- The tolerance for node matching may need adjustment
- Check the `_find_closest_node()` method's tolerance parameter

**Issue**: Chinese characters appear as garbled text
- Ensure your terminal and text editor support UTF-8 encoding
- The script uses UTF-8 by default

## License

This converter is provided as-is for educational and personal use.
