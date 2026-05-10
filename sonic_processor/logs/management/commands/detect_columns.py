"""
Management command to test column mapping on a file
Usage: python manage.py detect_columns <file_path> [--skip-rows N]
"""
from django.core.management.base import BaseCommand
import json
from ...column_mapper import analyze_columns, get_column_mapping_summary


class Command(BaseCommand):
    help = 'Analyze and suggest column mappings for a sonic log file'
    
    def add_arguments(self, parser):
        parser.add_argument('file_path', type=str, help='Path to the file to analyze')
        parser.add_argument('--skip-rows', type=int, default=0, help='Number of header rows to skip')
        parser.add_argument('--json', action='store_true', help='Output as JSON')
    
    def handle(self, *args, **options):
        file_path = options['file_path']
        skip_rows = options['skip_rows']
        output_json = options['json']
        
        self.stdout.write(f"Analyzing file: {file_path}")
        self.stdout.write(f"Skipping {skip_rows} header rows\n")
        
        # Run analysis
        analysis = analyze_columns(file_path, skip_rows=skip_rows)
        
        if analysis['status'] != 'success':
            self.stdout.write(self.style.ERROR(f"Error: {analysis.get('error')}"))
            return
        
        # Get summary
        summary = get_column_mapping_summary(analysis)
        
        if output_json:
            self.stdout.write(json.dumps(summary, indent=2))
        else:
            self._print_summary(summary, analysis)
    
    def _print_summary(self, summary, analysis):
        """Print human-readable summary"""
        self.stdout.write(self.style.SUCCESS(f"\n✓ Analysis Complete"))
        self.stdout.write(f"Total columns: {summary['total_columns']}")
        self.stdout.write(f"Summary: {summary['summary']}\n")
        
        # High confidence
        if summary['high_confidence']:
            self.stdout.write(self.style.SUCCESS("HIGH CONFIDENCE (Ready to use):"))
            for col, suggestion in summary['high_confidence'].items():
                self.stdout.write(f"  • {col:25} → {suggestion['type']:25} ({suggestion['confidence']:.0f}%)")
                self.stdout.write(f"      Reason: {suggestion['reason']}")
        
        # Medium confidence
        if summary['medium_confidence']:
            self.stdout.write(self.style.WARNING("\nMEDIUM CONFIDENCE (Review recommended):"))
            for col, suggestion in summary['medium_confidence'].items():
                self.stdout.write(f"  • {col:25} → {suggestion['type']:25} ({suggestion['confidence']:.0f}%)")
                self.stdout.write(f"      Reason: {suggestion['reason']}")
        
        # Low confidence
        if summary['low_confidence']:
            self.stdout.write(self.style.WARNING("\nLOW CONFIDENCE (Manual mapping needed):"))
            for col, suggestion in summary['low_confidence'].items():
                self.stdout.write(f"  • {col:25} → {suggestion['type']:25} ({suggestion['confidence']:.0f}%)")
                self.stdout.write(f"      Reason: {suggestion['reason']}")
        
        # Unmapped
        if summary['unmapped']:
            self.stdout.write(self.style.ERROR("\nUNMAPPED (Cannot identify):"))
            for col, suggestion in summary['unmapped'].items():
                sample = suggestion.get('sample_values', [])[:3]
                self.stdout.write(f"  • {col:25} (samples: {', '.join(sample)})")
