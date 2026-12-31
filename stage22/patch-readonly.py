from pathlib import Path
s=Path('.')
p=s/'drivers/ufs/ufs-uclass.c'
t=p.read_text()
key='\tu8 scsi_status;\n\n\tpccb->status = 0;'
guard='''\tu8 scsi_status;

/* Diagnostic build: allow only data-in/read-only SCSI CDBs.
 * No write, UNMAP, format, mode select, security protocol out or vendor opcode. */
\tswitch (pccb->cmd[0]) {
\tcase 0x00: /* TEST UNIT READY */
\tcase 0x03: /* REQUEST SENSE */
\tcase 0x12: /* INQUIRY */
\tcase 0x25: /* READ CAPACITY (10) */
\tcase 0x28: /* READ (10) */
\tcase 0x88: /* READ (16) */
\t\tbreak;
\tcase 0x9e: /* SERVICE ACTION IN (16), READ CAPACITY only */
\t\tif ((pccb->cmd[1] & 0x1f) != 0x10)
\t\t\treturn -EROFS;
\t\tbreak;
\tdefault:
\t\treturn -EROFS;
\t}
\tif (pccb->datalen && pccb->dma_dir == DMA_TO_DEVICE)
\t\treturn -EROFS;

\tpccb->status = 0;'''
assert t.count(key)==1;t=t.replace(key,guard);p.write_text(t)
p=s/'drivers/scsi/scsi.c';t=p.read_text()
for function in ('scsi_write','scsi_erase'):
    k=t.index('static ulong '+function+'('); op=t.index('{',k); depth=1;i=op+1
    while depth:
        if t[i]=='{':depth+=1
        elif t[i]=='}':depth-=1
        i+=1
    t=t[:op]+'{\n\t/* Hard read-only guard: never issue a write or unmap. */\n\treturn 0;\n}'+t[i:]
p.write_text(t)
p=s/'cmd/Makefile';t=p.read_text();p.write_text(t+'\nobj-y += macc-ufs-ro.o\n')
