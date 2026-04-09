import arcpy
import os
import glob
import pandas as pd
import shutil
import time
import re
def mkdir(a):
    if not os.path.exists(a):
        os.makedirs(a)


arcpy.env.parallelProcessingFactor = '60%'
print("Start : %s" % time.ctime())
arcpy.env.overwriteOutput = True
datadir = r'C:\Changzhou 1-meter resolution land cover data-raster'##Data for Validity Assessment of POI Data\03 Auxiliary data for preprocessing\Changzhou 1-meter resolution land cover data-raster
tempout = r'D:\temp'
work_GDB = r'D:\Original data for the study area.gdb'##Data for Validity Assessment of POI Data\01_Original data for the study area
arcpy.env.workspace = work_GDB

mkdir(tempout)

##list（Remove duplicates）
def list_deldup(list,outlist):
    for i in list:
        if i not in outlist:
            outlist.append(i)
    print(outlist)
    return outlist

##buffer
def create_buffer(input_buffer_file,out_buffer_file,distance):

    arcpy.analysis.PairwiseBuffer(input_buffer_file, out_buffer_file, distance, 'ALL')

##space join
def  spatial_join(input_file1,input_file2,out_file):
    arcpy.analysis.SpatialJoin(input_file1, input_file2, out_file, "JOIN_ONE_TO_ONE", "KEEP_ALL")

##export table
def out_tables(in_table,out_table):
    arcpy.conversion.ExportTable(in_table, out_table)

##select elements by attributes and export
def select_poi(inputdata,name):
    sql = "poi_id = '{}'".format(name)
    poi_sel = arcpy.management.SelectLayerByAttribute(inputdata, 'NEW_SELECTION', sql)
    arcpy.management.CopyFeatures(poi_sel, name)

##Select multiple elements by attribute
def select_droppoi(inputdata,name,sql):
    poi_sel = arcpy.management.SelectLayerByAttribute(inputdata, 'NEW_SELECTION', sql)
    arcpy.management.CopyFeatures(poi_sel, name)

##Read the element attribute table
def read_filed(inputname,fileds):
    values = [row[0] for row in arcpy.da.SearchCursor(inputname, fileds)]
    return values
pois = ['科教文卫','住宅', '工厂企业', '购物', '餐饮', '生活服务', '酒店','医疗设施', '体育休闲', '风景名胜', '政府及社会团体', '交通设施']
final_nf = pd.DataFrame()
for poidata in pois:
    ##Generating road buffers
    input_buffer_file = r'道路'##03 Auxiliary data for preprocessing\Changzhou road data
    out_buffer_file = r'道路缓冲区'
    if poidata == '生活服务':
        distance = '0 Meters'
    else:
        distance = '1.5 Meters'
    create_buffer(input_buffer_file,out_buffer_file,distance)
    ##Generating road buffers

    ##Road space join
    input_poi = poidata
    input_road = out_buffer_file
    out_file_road = poidata+'_道路'+'spatial'
    spatial_join(input_poi,input_road,out_file_road)
   

  
    in_table_road = out_file_road
    out_table_road = tempout+'\\'+out_file_road+'.csv'
    out_tables(in_table_road,out_table_road)


    ##Land use space join
    input_poi = poidata
    input_LU = r'RasterT_Extract1'
    out_file_LU = poidata+'_土地利用'+'spatial'
    spatial_join(input_poi,input_LU,out_file_LU)
    ##Land use space join


    ##output table
    in_table_LU = out_file_LU
    out_table_LU = tempout+'\\'+out_file_LU+'.csv'
    out_tables(in_table_LU,out_table_LU)
    ##output table

    ##Statistical road-related valid and invalid POIs
    csv_table_road = out_table_road
    df_road = pd.read_csv(csv_table_road)
    if poidata == '交通设施':
        unvalid_POI_road = pd.DataFrame(df_road.loc[(df_road['Join_Count'] == 1) & (df_road['小类'] != '公交车站相关')])
        valid_POI_road  = pd.DataFrame(df_road.loc[(df_road['Join_Count'] == 0) | (df_road['小类'] == '公交车站相关')])
        unvalid_POI_road.reset_index()
        valid_POI_road.reset_index()
        unvalid_POI_road.to_csv(tempout+'\\'+poidata+'_unvalid_POI_road.csv',encoding='gbk')
        valid_POI_road.to_csv(tempout+'\\'+poidata+'_valid_POI_road.csv',encoding='gbk')
    else:
        unvalid_POI_road = pd.DataFrame(df_road.loc[df_road['Join_Count'] == 1])
        valid_POI_road  = pd.DataFrame(df_road.loc[df_road['Join_Count'] == 0])
        unvalid_POI_road.reset_index()
        valid_POI_road.reset_index()
        unvalid_POI_road.to_csv(tempout+'\\'+poidata+'_unvalid_POI_road.csv',encoding='gbk')
        valid_POI_road.to_csv(tempout+'\\'+poidata+'_valid_POI_road.csv',encoding='gbk')
    ##Statistical road-related valid and invalid POIs

    ##Statistical land-use related valid-invalid POIs
    csv_table_LU = out_table_LU
    df_LU = pd.read_csv(csv_table_LU)

    if poidata == ('生活服务' or '体育休闲'):
        unvalid_POI_LU = pd.DataFrame(df_LU.loc[(df_LU.gridcode == 9)])
        valid_POI_LU = pd.DataFrame(df_LU.loc[(df_LU.gridcode != 9)])
    elif poidata == '风景名胜':
        unvalid_POI_LU = pd.DataFrame()
        valid_POI_LU = pd.DataFrame(df_LU)
    else:
        unvalid_POI_LU = pd.DataFrame(df_LU.loc[(df_LU.gridcode != 6) & (df_LU.gridcode != 1) & (df_LU.gridcode != 5) & (df_LU.gridcode != 7)])
        valid_POI_LU = pd.DataFrame(df_LU.loc[(df_LU.gridcode == 6) | (df_LU.gridcode == 1) | (df_LU.gridcode == 5) | (df_LU.gridcode == 7)])
    unvalid_POI_LU.reset_index()
    valid_POI_LU.reset_index()
    unvalid_POI_LU.to_csv(tempout+'\\'+poidata+'_unvalid_POI_LU.csv',encoding='gbk')
    valid_POI_LU.to_csv(tempout+'\\'+poidata+'_valid_POI_LU.csv',encoding='gbk')
    ##Statistical land-use related valid-invalid POIs

    ##merger table
    list1 = unvalid_POI_road['poi_id'].tolist()+unvalid_POI_LU['poi_id'].tolist()
    list_un_drop = []
    list_deldup(list1,list_un_drop)
    list_un_df = pd.DataFrame(list_un_drop)

    list2= valid_POI_road['poi_id'].tolist()+valid_POI_LU['poi_id'].tolist()
    list_drop = []
    list_deldup(list2,list_drop)
    list_df = pd.DataFrame(list_drop)
    valid_POI_count = len(list_drop)
    unvalid_POI_count = len(list_un_drop)
    list_un_df.to_csv(tempout+'\\'+poidata+'_unvalid_POI_ALL.csv',encoding='gbk')
    list_df.to_csv(tempout+'\\'+poidata+'_valid_POI_ALL.csv',encoding='gbk')
    ##merger table

    ##Export all property sheets
    out_poi = tempout+"\\"+poidata+"_POI.csv"
    out_tables(poidata,out_poi)
    ##Export all property sheets

    ##Filtering POIs with exactly identical categories and names
    df_poi_nf = pd.read_csv(out_poi)
    df_poi_nf_bool = df_poi_nf.duplicated(subset=['名称','类别'],keep=False)
    df_poi_nf_dup = df_poi_nf.loc[df_poi_nf_bool == True]
    pd.DataFrame(df_poi_nf_dup).reset_index().to_csv(tempout+"\\"+poidata+"_全部范围内重复POI.csv",encoding='gbk')
    ##Filtering POIs with exactly identical categories and names
    if poidata == ('住宅' or '购物' or '餐饮' or '医疗设施' or '体育休闲' or '政府及社会团体' or '工厂企业' or '酒店' or '科教文卫' or '风景名胜'):
        ##Generate POI buffer
        poi_names = list(df_poi_nf_dup['poi_id'])
        if poidata == ('住宅' or '购物' or '餐饮' or '医疗设施' or '体育休闲' or '政府及社会团体'):
            distance_poi = '500 Meters'
        elif poidata == ('工厂企业' or '酒店'):
            distance_poi = '1000 Meters'
        elif poidata == '科教文卫':
            distance_poi = '1500 Meters'
        elif poidata == '风景名胜':
            distance_poi = '2000 Meters'
        else:
            continue
        for poi_name in poi_names:
            select_poi(poidata,poi_name)
            out_poi_buffer = poi_name+'buffer'
            create_buffer(poi_name,out_poi_buffer,distance_poi)
        ##Generate POI buffer

        ##Spatial join, counting the number of duplicate points in the buffer
        dup_poi_name = list(df_poi_nf_dup['名称'])
        dup_poi_class = list(df_poi_nf_dup['类别'])
        list_new = []
        for i,j in zip(dup_poi_class,dup_poi_name):
            list_new.append(i+'_'+j)
        list_new2 = []

        list_deldup(list_new,list_new2)
        nf2 = pd.DataFrame()
        for poi_name in list_new2:
            sing_name1 = poi_name.split('_')[1]
            sing_name2 = poi_name.split('_')[0]
            df_temp = df_poi_nf_dup.loc[(df_poi_nf_dup['名称']==sing_name1) & (df_poi_nf_dup['类别']==sing_name2)]
            temp1 = df_temp['poi_id']
            sql2 = ""
            first_condition = True
            for temp2 in temp1:
                if first_condition:
                    # If it is the first condition, do not add AND
                    sql2 += "poi_id = '{}'".format(temp2)
                    first_condition = False
                else:
                    # For subsequent conditions, add AND
                    sql2 += " OR poi_id = '{}'".format(temp2)
            poi_name2 = re.sub(r'[^a-zA-Z0-9\s\u4e00-\u9fff]', '', poi_name)
            select_droppoi(poidata,poi_name2,sql2)
            for temp2 in temp1:
                out_poi2 = temp2+'buffdup'
                input_buff = temp2+'buffer'
                spatial_join(input_buff, poi_name2, out_poi2)
            for temp2 in temp1:
                out_poi2 = temp2+'buffdup'
                input_buff = temp2+'buffer'
                fileds = 'Join_Count'
                values = read_filed(out_poi2,fileds)
                nf2 = nf2.append(pd.DataFrame({"class": [poi_name2],"name":[temp2], "count":[values[0]]}))
        nf2.to_csv(tempout+"\\"+poidata+"_缓冲区内重复POI.csv",encoding='gbk')

        ##Spatial join, counting the number of duplicate points in the buffer


        ##Calculate the redundancy rate for class m POIs
        lst_t1 = []
        lst_t2 = unvalid_POI_road['poi_id'].tolist()
        lst_t3 = []
        lst_t4 = unvalid_POI_LU['poi_id'].tolist()
        list_deldup(lst_t2,lst_t1)
        list_deldup(lst_t4,lst_t3)
        road_value = len(unvalid_POI_road)-len(lst_t1)
        LU_value = len(unvalid_POI_LU)-len(lst_t3)

        final_unvpoi_value = len(list_un_drop)+road_value+LU_value
        final_vpoi_value = len(df_poi_nf) -final_unvpoi_value
        nf3 = pd.read_csv(tempout+"\\"+poidata+"_缓冲区内重复POI.csv",encoding='gbk')
        count_poi = list(nf3['count'])
        lst_count = []
        for z in count_poi:
            value2 = (z-1)/z
            lst_count.append(value2)
        Pm = sum(lst_count)/len(df_poi_nf)
        Em =(final_vpoi_value-sum(lst_count))/len(df_poi_nf)
        final_nf = final_nf.append(pd.DataFrame({"name": [poidata], "重复项E(Xm-1)": [sum(lst_count)],"总数": [len(df_poi_nf)],"有效个数Ym": [final_vpoi_value],"冗余率Pm": [Pm],"有效性Em": [Em]}))
    else:
        lst_t1 = []
        lst_t2 = unvalid_POI_road['poi_id'].tolist()
        lst_t3 = []
        lst_t4 = unvalid_POI_LU['poi_id'].tolist()
        list_deldup(lst_t2,lst_t1)
        list_deldup(lst_t4,lst_t3)
        road_value = len(unvalid_POI_road)-len(lst_t1)
        LU_value = len(unvalid_POI_LU)-len(lst_t3)

        final_unvpoi_value = len(list_un_drop)+road_value+LU_value
        final_vpoi_value = len(df_poi_nf) -final_unvpoi_value

        Em = (final_vpoi_value - 0) / len(df_poi_nf)
        final_nf = final_nf.append(pd.DataFrame({"name": [poidata], "重复项E(Xm-1)": [0], "总数": [len(df_poi_nf)],"有效个数Ym": [final_vpoi_value], "冗余率Pm": [0], "有效性Em": [Em]}))

final_nf.to_csv(tempout+"\\"+"最终结果.csv",encoding='gbk')
