Excel and SharePoint Lookup Sync for Splunk

**Download:** [TA-excel_sharepoint_lookup_sync_for_splunk-1.2.0.tgz](https://github.com/zmour/TA-excel_sharepoint_lookup_sync_for_splunk/releases/latest)
===========================================

The asset list, the VIP list, the allowed IPs, the cost centers: they live in an Excel file that the business
maintains in SharePoint or OneDrive, and someone re-uploads it to Splunk by hand. This add-on reads the file through
Microsoft Graph whenever it changes and publishes it as a Splunk lookup available in every app.
Splunk Enterprise (heavy forwarder or search head) and Splunk Cloud Platform (Victoria).

Setup
1. Entra ID app registration with the Microsoft Graph application permission Sites.Selected (then grant it read on
   the sites you use) or Files.Read.All. Client secret.
2. Configuration > Microsoft 365 tenant: tenant ID, client ID, client secret, cloud.
3. Inputs > Excel or CSV to lookup:
   - SharePoint: site as contoso.sharepoint.com/sites/Security, library (default Documents), file path /Lookups/assets.xlsx
   - OneDrive: the user's principal name and the file path
   - worksheet (default first), header row (default 1), lookup name, optional key column
4. Proxy (http, socks4, socks5) and log level under Configuration.

Behaviour
- The file is downloaded only when its eTag changes. The lookup (KV Store collection excel_<lookup name>, lookup
  definition <lookup name>, shared globally, read for everyone) is replaced as a whole.
- Column names are cleaned (lower case, spaces and symbols become _, duplicates numbered). Empty rows are ignored.
  With a key column, rows with an empty or duplicate key are skipped and counted.
- .xlsx and .xlsm (values, shared and inline strings, booleans; formulas give their last computed value; dates come
  as Excel serial numbers) and .csv (comma, semicolon or tab, UTF-8).
- Every run writes an audit event (sourcetype excel:lookup:sync): status updated / unchanged / error, rows, columns,
  skipped rows, file eTag, last modified time and author.

Use the lookup anywhere: | inputlookup assets_from_excel   or   ... | lookup assets_from_excel ip OUTPUT owner

Support: ali.zemour@gmail.com

Release notes
-------------
1.2.0
- New icon and logo.
- Proxy: if the proxy settings cannot be read, the collection now stops and logs the error instead of silently going out without the proxy.
- CSV files with a single column (for example a list of IP addresses) are now accepted.

## License

Apache-2.0. Bundled libraries keep their own license.
