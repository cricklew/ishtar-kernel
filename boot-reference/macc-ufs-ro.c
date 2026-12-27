/* Storage boot candidate. All UFS/SCSI data writes blocked in lower layer.
 * Refuse to read any filesystem unless the exact approved target geometry exists.
 * No recovery image or Android partition is modified. */
#include <command.h>
#include <blk.h>
#include <part.h>
#include <scsi.h>
#include <ufs.h>
#include <env.h>
#include <linux/string.h>

static int exact(struct blk_desc *d, int no, const char *name, u64 start, u64 size)
{
    struct disk_partition p;
    memset(&p, 0, sizeof(p));
    if (part_get_info(d, no, &p))
        return 0;
    return !strcmp((char *)p.name,name) && p.start==start && p.size==size;
}

static int do_macc_ufs_ro(struct cmd_tbl *cmdtp, int flag, int argc,
                         char *const argv[])
{
    struct blk_desc *d;
    char bootpart[24];
    int i,count=0,candidate=-1;
    env_set("macc_part", NULL);
    puts("MACC read-only storage boot candidate\n");
    if (ufs_probe_dev(0) || scsi_scan(false))
        return CMD_RET_FAILURE;
    for (i=0;i<16;i++) {
        d=blk_get_devnum_by_uclass_id(UCLASS_SCSI,i);
        if(!d || !d->lba || !d->blksz) continue;
        count++;
        if(d->blksz!=4096 || d->lba!=124322816ULL) continue;
        if(!exact(d,29,"super",735296ULL,2359296ULL) ||
           !exact(d,30,"userdata",3094592ULL,87673536ULL) ||
           !exact(d,31,"ishtar_boot",90768128ULL,262144ULL) ||
           !exact(d,32,"ishtar_root",91030272ULL,33292539ULL)) {
            puts("Target Fedora partitions missing or geometry differs; no filesystem read.\n");
            continue;
        }
        if(candidate>=0) return CMD_RET_FAILURE;
        candidate=i;
    }
    if (count!=6 || candidate<0) {
        puts("STOP: storage boot prerequisites not met. Android remains untouched.\n");
        return CMD_RET_FAILURE;
    }
    snprintf(bootpart,sizeof(bootpart),"%d:31",candidate);
    if(env_set("macc_part",bootpart))return CMD_RET_FAILURE;
    printf("PASS: exact Fedora storage geometry verified; boot partition %s\n", bootpart);
    return CMD_RET_SUCCESS;
}
U_BOOT_CMD(macc_ufs_ro,1,0,do_macc_ufs_ro,"READ ONLY verify Fedora partition geometry","");
