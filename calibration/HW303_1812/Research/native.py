# Entries identified directly in the HW303 program or in restructured records.
from dataset import *
def dtc(n):
 v=word(0x4ac6c+2*n)
 return 'PCBU'[v>>14]+f'{v&0x3fff:04X}'
assert words(0x4ac6c,42)==words(0x4acfe,42)
DTC='|'.join(f'{i:02} {dtc(i)}' for i in range(42))
def add_native(add):
 add(0x44124,46,'Diagnostic event records - six byte fields','The program selects one of 42 records using six times the event index. Labels show the base diagnostic code. Individual byte meanings are unresolved.','u8',n=252,rows=42,x='Byte in record',y='Index and base DTC',yl=DTC)
 add(0x44220,46,'Diagnostic status handling - selection A','Tested before several status update branches. The associated record sets start at 0x44124 and 0x44222. The individual modes are unresolved.','u8')
 add(0x44221,46,'Diagnostic status handling - selection B','Read in the event update routine. M3 has zero here while M2 has one. The two stored values do not establish all possible modes.','u8')
 add(0x44222,46,'Diagnostic event records - four byte fields','The event index selects a four-byte record. Functions at 0x16A0E, 0x16A1C and 0x16A2E read individual columns. The base DTC can be replaced at run time.','u8',n=168,rows=42,x='Byte in record',y='Index and base DTC',yl=DTC)
 for i,desc in enumerate(['Gate before the index 35 status call. The base record is P0606.','Tests this byte before a loop of 64 memory reads. The exact test purpose remains open.','Gate before the index 32 status call. The base record is P0604.','Gates a saved status and the index 34 status call. The base record is P0601.']):
  add(0x442e7+i,39,['P0606 status branch','Block test branch','P0604 status branch','P0601 status branch'][i],desc,'u8')
 add(0x46594,46,'Status reporting for event 39','Two paths test this byte before the event 39 call. The base record contains U1601. The input source remains unresolved.','u8')
 add(0x4866c,47,'Diagnostic summary inclusion by event','The summary loop walks 42 bytes in parallel with the event index and checks the corresponding record when this byte is nonzero.','u8',n=42,rows=42,x='Flag',xl='Value',y='Index and base DTC',yl=DTC)
 add(0x4889c,18,'Heater calculation input','The heater routines zero-extend this byte as the third argument to a shared calculation. Its physical scale is unresolved.','u8')
 add(0x49413,46,'Conditional diagnostic report selection','This byte affects a status branch for event numbers 105 and 106 and several monitor reporting paths. The detailed mode semantics are unresolved.','u8')
 add(0x49416,46,'Diagnostic readiness speed threshold','The routine compares engine RPM against this word before testing the 32-bit interval at 0x49418.',unit='RPM')
 add(0x49418,46,'Diagnostic readiness interval','Both words are loaded into the elapsed-time comparison after the speed test. The timer unit is unresolved.','u32')
 add(0x4941c,46,'Monitor masks by diagnostic event','For each selected event the code combines five bytes using bitwise OR. The 42 rows use the same event index as the diagnostic record tables. Individual bit meanings are unresolved.','u8',n=210,rows=42,x='Mask byte',y='Index and base DTC',yl=DTC)
 add(0x494ee,46,'Additional monitor mask rows','Eight additional five-byte masks are combined by the second loop. Row numbers are selection indices. No diagnostic code assignment has been made.','u8',n=40,rows=8,x='Mask byte',y='Selection index')
 for j,(nm,desc) in enumerate([
 ('State transition comparison A','The state dispatcher tests a word in RAM against this boundary. The signal identity is unresolved.'),
 ('State transition comparison B','Compared to the same input word in a separate state of the dispatcher.'),
 ('State transition interval A','Elapsed-time test applied after comparison A. Timer units are unresolved.'),
 ('State transition interval B','Elapsed-time test used at three branches of the same state machine.'),
 ('State wait interval','Elapsed-time threshold before the state byte is assigned 2.'),
 ('Repeat test interval','Shared elapsed-time threshold in the repeated update paths.')]):
  add(0x4953e+j*2,42,nm,desc)
 for t,nm,desc,fmt in [
 (0x4a5b4,'Knock test interval A','Zero-extended byte used as an elapsed-time threshold before a test sequence.','u8'),
 (0x4a5b5,'Knock test interval B','Zero-extended byte used by a second timing comparison in the test sequence.','u8'),
 (0x4a5b6,'Knock test interval C','A word used as a waiting interval when the stored sample is below 0x4A5B8.','u16'),
 (0x4a5b8,'Knock test stored sample limit','The routine checks a stored channel value against this word before an elapsed-time test.','u16'),
 (0x4a5ba,'Knock test difference limit','Compared with the magnitude of the difference between successive reference values.','u16'),
 (0x4a5bc,'Knock test count boundary','Compared with a byte counter in the reference sample path.','u8')]:
  add(t,26,nm,desc,fmt)
 add(0x4ad56,2,'Coil feedback correction indices','The channel group selects one of two indices for the feedback calculation. These two bytes replace separate coil index scalars on HW023.','u8',n=2,x='Coil group')
 return
