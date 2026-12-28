
import import_declare_test

from splunktaucclib.rest_handler.endpoint import (
    field,
    validator,
    RestModel,
    DataInputModel,
)
from splunktaucclib.rest_handler import admin_external, util
from splunktaucclib.rest_handler.admin_external import AdminExternalHandler
import logging

util.remove_http_proxy_env_vars()


special_fields = [
    field.RestField(
        'name',
        required=True,
        encrypted=False,
        default=None,
        validator=validator.AllOf(
            validator.Pattern(
                regex=r"""^[a-zA-Z]\w*$""", 
            ), 
            validator.String(
                max_len=100, 
                min_len=1, 
            )
        )
    )
]

fields = [
    field.RestField(
        'account',
        required=True,
        encrypted=False,
        default=None,
        validator=None
    ), 
    field.RestField(
        'interval',
        required=True,
        encrypted=False,
        default='3600',
        validator=validator.AllOf(
            validator.Pattern(
                regex=r"""^((?:-1|\d+(?:\.\d+)?)|(([\*\d{1,2}\,\-\/]+\s){4}[\*\d{1,2}\,\-\/]+))$""", 
            ), 
            validator.Number(
                max_val=86400, 
                min_val=10, 
            )
        )
    ), 
    field.RestField(
        'index',
        required=True,
        encrypted=False,
        default='default',
        validator=validator.IndexName()
    ), 
    field.RestField(
        'location',
        required=True,
        encrypted=False,
        default='sharepoint',
        validator=None
    ), 
    field.RestField(
        'site',
        required=True,
        encrypted=False,
        default=None,
        validator=validator.String(
            max_len=512, 
            min_len=1, 
        )
    ), 
    field.RestField(
        'library',
        required=False,
        encrypted=False,
        default='Documents',
        validator=validator.String(
            max_len=256, 
            min_len=0, 
        )
    ), 
    field.RestField(
        'file_path',
        required=True,
        encrypted=False,
        default=None,
        validator=validator.AllOf(
            validator.String(
                max_len=1024, 
                min_len=1, 
            ), 
            validator.Pattern(
                regex=r"""^/.+\.(xlsx|xlsm|csv|XLSX|XLSM|CSV)$""", 
            )
        )
    ), 
    field.RestField(
        'sheet',
        required=False,
        encrypted=False,
        default=None,
        validator=validator.String(
            max_len=128, 
            min_len=0, 
        )
    ), 
    field.RestField(
        'header_row',
        required=False,
        encrypted=False,
        default='1',
        validator=validator.AllOf(
            validator.String(
                max_len=3, 
                min_len=0, 
            ), 
            validator.Pattern(
                regex=r"""^[1-9][0-9]{0,2}$""", 
            )
        )
    ), 
    field.RestField(
        'lookup_name',
        required=True,
        encrypted=False,
        default=None,
        validator=validator.AllOf(
            validator.String(
                max_len=64, 
                min_len=1, 
            ), 
            validator.Pattern(
                regex=r"""^[a-zA-Z][a-zA-Z0-9_]{1,63}$""", 
            )
        )
    ), 
    field.RestField(
        'key_column',
        required=False,
        encrypted=False,
        default=None,
        validator=validator.String(
            max_len=128, 
            min_len=0, 
        )
    ), 

    field.RestField(
        'disabled',
        required=False,
        validator=None
    )

]
model = RestModel(fields, name=None, special_fields=special_fields)



endpoint = DataInputModel(
    'excel_lookup_sync',
    model,
)


if __name__ == '__main__':
    logging.getLogger().addHandler(logging.NullHandler())
    admin_external.handle(
        endpoint,
        handler=AdminExternalHandler,
    )
