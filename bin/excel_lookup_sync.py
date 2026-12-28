import import_declare_test

import sys

from splunklib import modularinput as smi
from excel_lookup_sync_helper import stream_events, validate_input


class EXCEL_LOOKUP_SYNC(smi.Script):
    def __init__(self):
        super(EXCEL_LOOKUP_SYNC, self).__init__()

    def get_scheme(self):
        scheme = smi.Scheme('excel_lookup_sync')
        scheme.description = 'Excel or CSV to lookup'
        scheme.use_external_validation = True
        scheme.streaming_mode_xml = True
        scheme.use_single_instance = False

        scheme.add_argument(
            smi.Argument(
                'name',
                title='Name',
                description='Name',
                required_on_create=True
            )
        )
        scheme.add_argument(
            smi.Argument(
                'account',
                required_on_create=True,
            )
        )
        scheme.add_argument(
            smi.Argument(
                'location',
                required_on_create=True,
            )
        )
        scheme.add_argument(
            smi.Argument(
                'site',
                required_on_create=True,
            )
        )
        scheme.add_argument(
            smi.Argument(
                'library',
                required_on_create=False,
            )
        )
        scheme.add_argument(
            smi.Argument(
                'file_path',
                required_on_create=True,
            )
        )
        scheme.add_argument(
            smi.Argument(
                'sheet',
                required_on_create=False,
            )
        )
        scheme.add_argument(
            smi.Argument(
                'header_row',
                required_on_create=False,
            )
        )
        scheme.add_argument(
            smi.Argument(
                'lookup_name',
                required_on_create=True,
            )
        )
        scheme.add_argument(
            smi.Argument(
                'key_column',
                required_on_create=False,
            )
        )
        return scheme

    def validate_input(self, definition: smi.ValidationDefinition):
        return validate_input(definition)

    def stream_events(self, inputs: smi.InputDefinition, ew: smi.EventWriter):
        return stream_events(inputs, ew)


if __name__ == '__main__':
    exit_code = EXCEL_LOOKUP_SYNC().run(sys.argv)
    sys.exit(exit_code)