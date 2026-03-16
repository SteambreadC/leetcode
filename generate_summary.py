import os
import re
import urllib.request
import json
import collections

def fetch_leetcode_problems():
    req = urllib.request.Request(
        'https://leetcode.com/api/problems/all/',
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    mapping = {}
    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            for item in data['stat_status_pairs']:
                stat = item['stat']
                diff = item['difficulty']['level']
                difficulty_str = 'Easy'
                if diff == 2: difficulty_str = 'Medium'
                elif diff == 3: difficulty_str = 'Hard'

                # Use frontend_question_id since that's what's typically in the file names
                mapping[stat['frontend_question_id']] = {
                    'title': stat['question__title'],
                    'difficulty': difficulty_str,
                    'title_slug': stat['question__title_slug']
                }
    except Exception as e:
        print('Error fetching from LeetCode API:', e)
    return mapping

def scan_local_files():
    # Exclude certain directories
    exclude_dirs = {'.git', '.idea', 'Drafts', 'ToBeReviewed', 'Others'}

    # Structure: categories[knowledge_point] = list of (question_id, file_path)
    categories = collections.defaultdict(list)

    for root, dirs, files in os.walk('.'):
        # Modify dirs in-place to skip excluded directories
        dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith('.')]

        for file in files:
            if not file.endswith('.py'):
                continue

            # Skip template files
            if file in ['main.py', 'template.py', 'plot.py']:
                continue

            # Extract number from filename
            # Looking for 1 or more digits at the start or after a non-word char
            match = re.search(r'(?:^|[\s_/-])(\d+)(?:[\s_.-]|$)', file)
            if not match:
                # Try just finding any number
                match = re.search(r'(\d+)', file)

            if match:
                question_id = int(match.group(1))

                # Determine knowledge point (folder name)
                # Remove leading './'
                clean_root = root[2:] if root.startswith('./') else root
                if clean_root == '.' or clean_root == '':
                    category = 'Uncategorized'
                else:
                    # Use the top-level directory as category, or full path if needed
                    # e.g., 'Grind 75/Week1' -> 'Grind 75' or keep the full path?
                    # The prompt says "按照考察知识点", so top level directory or second level might be better
                    parts = clean_root.split('/')
                    if parts[0] in ['Grind 75', 'OA']:
                        # These are not really knowledge points, but we'll use them as categories
                        category = clean_root
                    else:
                        category = parts[0]

                filepath = os.path.join(root, file)
                categories[category].append((question_id, filepath, file))

    return categories

def generate_markdown(categories, lc_mapping, output_file='Problems_Summary.md'):
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('# LeetCode Problems Summary\n\n')
        f.write('This is an automatically generated summary of all completed LeetCode problems, categorized by knowledge point and difficulty.\n\n')

        # Sort categories alphabetically
        for category in sorted(categories.keys()):
            f.write(f'## {category}\n\n')

            # Group by difficulty within category
            diff_groups = {'Easy': [], 'Medium': [], 'Hard': [], 'Unknown': []}

            for qid, filepath, filename in categories[category]:
                info = lc_mapping.get(qid)
                if info:
                    diff = info['difficulty']
                    title = info['title']
                    slug = info['title_slug']
                    link = f'https://leetcode.com/problems/{slug}/'
                    diff_groups[diff].append((qid, title, link, filepath, filename))
                else:
                    diff_groups['Unknown'].append((qid, filename, '', filepath, filename))

            for diff in ['Easy', 'Medium', 'Hard', 'Unknown']:
                if diff_groups[diff]:
                    f.write(f'### {diff}\n\n')
                    # Sort by question ID
                    sorted_probs = sorted(diff_groups[diff], key=lambda x: x[0])
                    for prob in sorted_probs:
                        if diff == 'Unknown':
                            qid, title, _, filepath, filename = prob
                            f.write(f'- [{qid}] `{filename}` (Path: `{filepath}`)\n')
                        else:
                            qid, title, link, filepath, filename = prob
                            f.write(f'- [{qid}. {title}]({link}) (Path: `{filepath}`)\n')
                    f.write('\n')

        print(f'Summary successfully written to {output_file}')

if __name__ == '__main__':
    print('Fetching LeetCode problem data...')
    lc_mapping = fetch_leetcode_problems()
    if not lc_mapping:
        print('Warning: Failed to fetch LeetCode data. Using local filenames only.')

    print('Scanning local files...')
    categories = scan_local_files()

    print('Generating Markdown summary...')
    generate_markdown(categories, lc_mapping)
